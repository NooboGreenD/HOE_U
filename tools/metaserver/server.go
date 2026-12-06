package main

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"sync"
	"time"
)

// Config — параметры метасервера.
type Config struct {
	DataDir  string        // каталог снапшотов persistence ("" = только память)
	TokenTTL time.Duration // время жизни неиспользованного токена handoff
	ZoneTTL  time.Duration // зона жива, пока heartbeat свежее
	Now      func() time.Time
	// IrisReviewPlayers — порог реальных клиентов на шард, после которого /shard/stats поднимает iris_review_due
	// (docs/16 §6.5, QUICKSTART_IRIS: «revisit при 20+ реальных игроках»).
	IrisReviewPlayers int
}

var (
	safeIDExpr   = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)
	knownTracks  = map[string]bool{"CraftAndLine": true, "ReconAndCaravan": true, "CombatAndSeam": true}
	knownFlows   = map[string]bool{"faucet": true, "sink": true, "transfer": true, "refund": true, "debug": true}
	maxReportPts = int64(100000) // защита от мусорного батча: больше за 5 с не начисляется
)

// Zone — запись реестра зон-процессов.
type Zone struct {
	Zone        string    `json:"zone"`
	Instance    string    `json:"instance"`
	Host        string    `json:"host"`
	Port        int       `json:"port"`
	MinX        float64   `json:"min_x"`
	MaxX        float64   `json:"max_x"`
	Players     int       `json:"players"`
	RegionOwner bool      `json:"region_owner"`
	LastSeen    time.Time `json:"-"`
	Alive       bool      `json:"alive"`
	AgeMs       int64     `json:"age_ms"`
	Restarts    int       `json:"restarts"`
}

type handoff struct {
	Token     string
	PlayerID  string
	FromZone  string
	ToZone    string
	Snapshot  json.RawMessage
	Arrival   json.RawMessage
	Created   time.Time
	Claimed   bool
	Dead      bool // просрочен или вытеснен — повторное использование запрещено
	DeadCause string
}

type handoffStats struct {
	Begun            int `json:"begun"`
	Claimed          int `json:"claimed"`
	Expired          int `json:"expired"`
	Superseded       int `json:"superseded"`
	TargetOffline    int `json:"target_offline"`
	RejectedReplay   int `json:"rejected_replay"`
	RejectedMismatch int `json:"rejected_mismatch"`
	RejectedUnknown  int `json:"rejected_unknown"`
}

// Server — состояние метасервера (всё под одним мьютексом: мок, нагрузка — единицы RPS).
type Server struct {
	cfg Config

	mu           sync.Mutex
	weather      int
	chars        map[string]json.RawMessage
	region       json.RawMessage
	zones        map[string]*Zone
	tokens       map[string]*handoff
	activeByPlr  map[string]string // player_id -> последний незакрытый токен
	owners       map[string]string // player_id -> зона, где игрок сейчас авторитетен (по claim)
	stats        handoffStats
	latenciesMs  []int64
	lastSeq      map[string]int64            // instance -> последний принятый seq батча
	campaign     map[string]map[string]int64 // zone -> track -> pts
	wheels       map[string]map[string]int64 // zone -> flow -> delta
	reportsTotal int
	reportsDup   int
	playersPeak  int
}

// NewServer создаёт сервер; при непустом DataDir подхватывает ранее сохранённые снапшоты.
func NewServer(cfg Config) *Server {
	if cfg.TokenTTL <= 0 {
		cfg.TokenTTL = 60 * time.Second
	}
	if cfg.ZoneTTL <= 0 {
		cfg.ZoneTTL = 15 * time.Second
	}
	if cfg.Now == nil {
		cfg.Now = time.Now
	}
	if cfg.IrisReviewPlayers <= 0 {
		cfg.IrisReviewPlayers = 20
	}
	s := &Server{
		cfg:         cfg,
		chars:       map[string]json.RawMessage{},
		zones:       map[string]*Zone{},
		tokens:      map[string]*handoff{},
		activeByPlr: map[string]string{},
		owners:      map[string]string{},
		lastSeq:     map[string]int64{},
		campaign:    map[string]map[string]int64{},
		wheels:      map[string]map[string]int64{},
	}
	s.loadDisk()
	return s
}

// Handler — маршруты HTTP.
func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/weather", s.handleWeather)
	mux.HandleFunc("/set", s.handleSetWeather)
	mux.HandleFunc("/persistence/character", s.handleCharacter)
	mux.HandleFunc("/persistence/region", s.handleRegion)
	mux.HandleFunc("/health", func(w http.ResponseWriter, _ *http.Request) { _, _ = w.Write([]byte("ok")) })
	mux.HandleFunc("/shard/register", s.handleRegister)
	mux.HandleFunc("/shard/zones", s.handleZones)
	mux.HandleFunc("/shard/report", s.handleReport)
	mux.HandleFunc("/shard/stats", s.handleStats)
	mux.HandleFunc("/handoff/begin", s.handleHandoffBegin)
	mux.HandleFunc("/handoff/claim", s.handleHandoffClaim)
	mux.HandleFunc("/campaign", s.handleCampaign)
	mux.HandleFunc("/economy", s.handleEconomy)
	return mux
}

// ------------------------------------------------------------------ утилиты

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func writeErr(w http.ResponseWriter, code int, msg string) {
	writeJSON(w, code, map[string]any{"ok": false, "error": msg})
}

func readBody(w http.ResponseWriter, r *http.Request, limit int64, dst any) ([]byte, bool) {
	if r.Method != http.MethodPost {
		writeErr(w, http.StatusMethodNotAllowed, "post_only")
		return nil, false
	}
	body, err := io.ReadAll(io.LimitReader(r.Body, limit))
	if err != nil {
		writeErr(w, http.StatusBadRequest, "read_failed")
		return nil, false
	}
	if dst != nil {
		if err := json.Unmarshal(body, dst); err != nil {
			writeErr(w, http.StatusBadRequest, "invalid_json")
			return nil, false
		}
	} else if !json.Valid(body) {
		writeErr(w, http.StatusBadRequest, "invalid_json")
		return nil, false
	}
	return body, true
}

func newToken() string {
	var b [16]byte
	if _, err := rand.Read(b[:]); err != nil {
		panic(err)
	}
	return hex.EncodeToString(b[:])
}

func (s *Server) writeDisk(name string, body []byte) {
	if s.cfg.DataDir == "" {
		return
	}
	_ = os.MkdirAll(s.cfg.DataDir, 0o755)
	_ = os.WriteFile(filepath.Join(s.cfg.DataDir, name), body, 0o644)
}

func (s *Server) loadDisk() {
	if s.cfg.DataDir == "" {
		return
	}
	entries, err := os.ReadDir(s.cfg.DataDir)
	if err != nil {
		return
	}
	for _, e := range entries {
		name := e.Name()
		raw, err := os.ReadFile(filepath.Join(s.cfg.DataDir, name))
		if err != nil || !json.Valid(raw) {
			continue
		}
		switch {
		case name == "region_ashwood.json":
			s.region = raw
		case len(name) > len("char_.json") && name[:5] == "char_" && filepath.Ext(name) == ".json":
			slot := name[5 : len(name)-5]
			if safeIDExpr.MatchString(slot) {
				s.chars[slot] = raw
			}
		}
	}
}

// sweepLocked гасит просроченные токены (вызывать под s.mu).
func (s *Server) sweepLocked(now time.Time) {
	for _, h := range s.tokens {
		if !h.Claimed && !h.Dead && now.Sub(h.Created) > s.cfg.TokenTTL {
			h.Dead, h.DeadCause = true, "expired"
			s.stats.Expired++
			if s.activeByPlr[h.PlayerID] == h.Token {
				delete(s.activeByPlr, h.PlayerID)
			}
			log.Printf("[HANDOFF] токен %s… игрока %s (%s -> %s) просрочен", h.Token[:8], h.PlayerID, h.FromZone, h.ToZone)
		}
		// Мёртвые и закрытые записи держим 10 TTL — для диагностики replay, потом чистим.
		if (h.Claimed || h.Dead) && now.Sub(h.Created) > 10*s.cfg.TokenTTL {
			delete(s.tokens, h.Token)
		}
	}
}

func (s *Server) zoneAliveLocked(z *Zone, now time.Time) bool {
	return z != nil && now.Sub(z.LastSeen) <= s.cfg.ZoneTTL
}

// ------------------------------------------------------------------ погода и persistence (совместимо с weather-mock)

func (s *Server) handleWeather(w http.ResponseWriter, _ *http.Request) {
	s.mu.Lock()
	st := s.weather
	s.mu.Unlock()
	writeJSON(w, http.StatusOK, map[string]any{"state": st, "ts": s.cfg.Now().UnixMilli()})
}

func (s *Server) handleSetWeather(w http.ResponseWriter, r *http.Request) {
	n, err := strconv.Atoi(r.URL.Query().Get("state"))
	if err != nil || n < 0 || n > 2 {
		http.Error(w, "state must be 0..2", http.StatusBadRequest)
		return
	}
	s.mu.Lock()
	s.weather = n
	s.mu.Unlock()
	s.handleWeather(w, r)
}

func (s *Server) handleCharacter(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodPost {
		var meta struct {
			SlotSlug string `json:"slot_slug"`
		}
		body, ok := readBody(w, r, 4<<20, &meta)
		if !ok {
			return
		}
		if !safeIDExpr.MatchString(meta.SlotSlug) {
			meta.SlotSlug = "Resonator_1"
		}
		s.mu.Lock()
		s.chars[meta.SlotSlug] = append(json.RawMessage(nil), body...)
		s.mu.Unlock()
		s.writeDisk("char_"+meta.SlotSlug+".json", body)
		log.Printf("[PERSISTENCE] Сохранён персонаж %s (%d байт)", meta.SlotSlug, len(body))
		writeJSON(w, http.StatusOK, map[string]any{"ok": true})
		return
	}

	slot := r.URL.Query().Get("slot")
	s.mu.Lock()
	defer s.mu.Unlock()
	if slot == "" {
		slots := make([]string, 0, len(s.chars))
		for k := range s.chars {
			slots = append(slots, k)
		}
		sort.Strings(slots)
		writeJSON(w, http.StatusOK, map[string]any{"slots": slots})
		return
	}
	raw, ok := s.chars[slot]
	if !ok {
		writeErr(w, http.StatusNotFound, "not_found")
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	_, _ = w.Write(raw)
}

func (s *Server) handleRegion(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodPost {
		body, ok := readBody(w, r, 8<<20, nil)
		if !ok {
			return
		}
		s.mu.Lock()
		s.region = append(json.RawMessage(nil), body...)
		s.mu.Unlock()
		s.writeDisk("region_ashwood.json", body)
		log.Printf("[PERSISTENCE] Сохранён регион Ashwood (%d байт)", len(body))
		writeJSON(w, http.StatusOK, map[string]any{"ok": true})
		return
	}
	s.mu.Lock()
	raw := s.region
	s.mu.Unlock()
	if len(raw) == 0 {
		writeErr(w, http.StatusNotFound, "not_found")
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	_, _ = w.Write(raw)
}

// ------------------------------------------------------------------ реестр зон

func (s *Server) handleRegister(w http.ResponseWriter, r *http.Request) {
	var in Zone
	if _, ok := readBody(w, r, 64<<10, &in); !ok {
		return
	}
	if !safeIDExpr.MatchString(in.Zone) || in.Port <= 0 || in.Port > 65535 {
		writeErr(w, http.StatusBadRequest, "bad_zone")
		return
	}
	if in.Host == "" {
		in.Host = "127.0.0.1"
	}
	now := s.cfg.Now()
	s.mu.Lock()
	prev := s.zones[in.Zone]
	in.LastSeen = now
	if prev != nil {
		in.Restarts = prev.Restarts
		if prev.Instance != "" && prev.Instance != in.Instance {
			in.Restarts++
			log.Printf("[SHARD] зона %s перезапущена: instance %s -> %s", in.Zone, prev.Instance, in.Instance)
		}
	} else {
		log.Printf("[SHARD] зона %s зарегистрирована: %s:%d, X ∈ [%.0f; %.0f], владелец региона=%v",
			in.Zone, in.Host, in.Port, in.MinX, in.MaxX, in.RegionOwner)
	}
	z := in
	s.zones[in.Zone] = &z
	alive := 0
	for _, zz := range s.zones {
		if s.zoneAliveLocked(zz, now) {
			alive++
		}
	}
	if total := s.playersTotalLocked(now); total > s.playersPeak {
		s.playersPeak = total
		if total >= s.cfg.IrisReviewPlayers {
			log.Printf("[SHARD] IRIS REVIEW: на шарде %d реальных клиентов (порог %d) — повторить замер QUICKSTART_IRIS", total, s.cfg.IrisReviewPlayers)
		}
	}
	s.mu.Unlock()
	writeJSON(w, http.StatusOK, map[string]any{"ok": true, "zones_alive": alive})
}

// playersTotalLocked — сумма клиентов по живым зонам (вызывать под s.mu).
func (s *Server) playersTotalLocked(now time.Time) int {
	total := 0
	for _, z := range s.zones {
		if s.zoneAliveLocked(z, now) {
			total += z.Players
		}
	}
	return total
}

func (s *Server) zonesSnapshot() []Zone {
	now := s.cfg.Now()
	s.mu.Lock()
	defer s.mu.Unlock()
	out := make([]Zone, 0, len(s.zones))
	for _, z := range s.zones {
		c := *z
		c.Alive = s.zoneAliveLocked(z, now)
		c.AgeMs = now.Sub(z.LastSeen).Milliseconds()
		out = append(out, c)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].MinX < out[j].MinX })
	return out
}

func (s *Server) handleZones(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]any{"zones": s.zonesSnapshot()})
}

// ------------------------------------------------------------------ handoff

type beginReq struct {
	PlayerID string          `json:"player_id"`
	FromZone string          `json:"from_zone"`
	ToZone   string          `json:"to_zone"`
	Snapshot json.RawMessage `json:"snapshot"`
	Arrival  json.RawMessage `json:"arrival"`
}

func (s *Server) handleHandoffBegin(w http.ResponseWriter, r *http.Request) {
	var in beginReq
	if _, ok := readBody(w, r, 4<<20, &in); !ok {
		return
	}
	if !safeIDExpr.MatchString(in.PlayerID) || !safeIDExpr.MatchString(in.ToZone) || !safeIDExpr.MatchString(in.FromZone) {
		writeErr(w, http.StatusBadRequest, "bad_ids")
		return
	}
	if in.FromZone == in.ToZone {
		writeErr(w, http.StatusBadRequest, "same_zone")
		return
	}
	if len(in.Snapshot) == 0 || !json.Valid(in.Snapshot) {
		writeErr(w, http.StatusBadRequest, "bad_snapshot")
		return
	}
	now := s.cfg.Now()
	s.mu.Lock()
	defer s.mu.Unlock()
	s.sweepLocked(now)

	target := s.zones[in.ToZone]
	if !s.zoneAliveLocked(target, now) {
		s.stats.TargetOffline++
		log.Printf("[HANDOFF] отказ: зона %s недоступна (игрок %s остаётся в %s)", in.ToZone, in.PlayerID, in.FromZone)
		writeErr(w, http.StatusConflict, "target_offline")
		return
	}
	// Один живой токен на игрока: новый вытесняет старый (защита от двойного входа по двум токенам).
	if old, ok := s.activeByPlr[in.PlayerID]; ok {
		if h := s.tokens[old]; h != nil && !h.Claimed && !h.Dead {
			h.Dead, h.DeadCause = true, "superseded"
			s.stats.Superseded++
		}
	}
	h := &handoff{
		Token:    newToken(),
		PlayerID: in.PlayerID,
		FromZone: in.FromZone,
		ToZone:   in.ToZone,
		Snapshot: append(json.RawMessage(nil), in.Snapshot...),
		Arrival:  append(json.RawMessage(nil), in.Arrival...),
		Created:  now,
	}
	s.tokens[h.Token] = h
	s.activeByPlr[in.PlayerID] = h.Token
	s.stats.Begun++
	log.Printf("[HANDOFF] begin %s… игрок %s: %s -> %s (%s:%d, снапшот %d байт)",
		h.Token[:8], h.PlayerID, h.FromZone, h.ToZone, target.Host, target.Port, len(h.Snapshot))
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":         true,
		"token":      h.Token,
		"to_zone":    target.Zone,
		"host":       target.Host,
		"port":       target.Port,
		"expires_ms": s.cfg.TokenTTL.Milliseconds(),
	})
}

type claimReq struct {
	Token    string `json:"token"`
	Zone     string `json:"zone"`
	PlayerID string `json:"player_id"`
}

func (s *Server) handleHandoffClaim(w http.ResponseWriter, r *http.Request) {
	var in claimReq
	if _, ok := readBody(w, r, 64<<10, &in); !ok {
		return
	}
	now := s.cfg.Now()
	s.mu.Lock()
	defer s.mu.Unlock()
	s.sweepLocked(now)

	h := s.tokens[in.Token]
	switch {
	case h == nil:
		s.stats.RejectedUnknown++
		writeErr(w, http.StatusNotFound, "unknown_token")
		return
	case h.Claimed:
		s.stats.RejectedReplay++
		log.Printf("[HANDOFF] REPLAY: повторный claim токена %s… игрока %s зоной %s — отклонён", h.Token[:8], h.PlayerID, in.Zone)
		writeErr(w, http.StatusConflict, "already_claimed")
		return
	case h.Dead:
		writeErr(w, http.StatusGone, h.DeadCause)
		return
	case h.ToZone != in.Zone || (in.PlayerID != "" && in.PlayerID != h.PlayerID):
		s.stats.RejectedMismatch++
		log.Printf("[HANDOFF] MISMATCH: токен %s… выдан %s/%s, предъявлен %s/%s", h.Token[:8], h.ToZone, h.PlayerID, in.Zone, in.PlayerID)
		writeErr(w, http.StatusForbidden, "zone_or_player_mismatch")
		return
	}
	h.Claimed = true
	if s.activeByPlr[h.PlayerID] == h.Token {
		delete(s.activeByPlr, h.PlayerID)
	}
	s.owners[h.PlayerID] = h.ToZone
	lat := now.Sub(h.Created).Milliseconds()
	s.latenciesMs = append(s.latenciesMs, lat)
	if len(s.latenciesMs) > 4096 {
		s.latenciesMs = s.latenciesMs[len(s.latenciesMs)-4096:]
	}
	s.stats.Claimed++
	snap := h.Snapshot
	h.Snapshot = nil // снапшот отдаётся ровно один раз
	log.Printf("[HANDOFF] claim %s… игрок %s принят зоной %s за %d мс", h.Token[:8], h.PlayerID, h.ToZone, lat)

	arrival := h.Arrival
	if len(arrival) == 0 {
		arrival = json.RawMessage("null")
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":         true,
		"player_id":  h.PlayerID,
		"from_zone":  h.FromZone,
		"snapshot":   snap,
		"arrival":    arrival,
		"latency_ms": lat,
	})
}

func percentile(sorted []int64, p float64) int64 {
	if len(sorted) == 0 {
		return 0
	}
	idx := int(float64(len(sorted)-1)*p + 0.5)
	return sorted[idx]
}

func (s *Server) handleStats(w http.ResponseWriter, _ *http.Request) {
	now := s.cfg.Now()
	s.mu.Lock()
	s.sweepLocked(now)
	lat := append([]int64(nil), s.latenciesMs...)
	st := s.stats
	pending := len(s.activeByPlr)
	owners := make(map[string]string, len(s.owners))
	for k, v := range s.owners {
		owners[k] = v
	}
	alive := 0
	for _, z := range s.zones {
		if s.zoneAliveLocked(z, now) {
			alive++
		}
	}
	reports, dups := s.reportsTotal, s.reportsDup
	playersNow, playersPeak := s.playersTotalLocked(now), s.playersPeak
	s.mu.Unlock()

	sort.Slice(lat, func(i, j int) bool { return lat[i] < lat[j] })
	var maxLat int64
	if len(lat) > 0 {
		maxLat = lat[len(lat)-1]
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"schema":      "hoe-shard-stats/1",
		"zones_alive": alive,
		"zones_total": len(s.zonesSnapshot()),
		"handoff":     st,
		"pending":     pending,
		"latency_ms":  map[string]int64{"p50": percentile(lat, 0.50), "p95": percentile(lat, 0.95), "max": maxLat, "n": int64(len(lat))},
		"owners":      owners,
		"reports":     map[string]int{"accepted": reports, "duplicate": dups},
		"players": map[string]any{
			"now":             playersNow,
			"peak":            playersPeak,
			"iris_threshold":  s.cfg.IrisReviewPlayers,
			"iris_review_due": playersPeak >= s.cfg.IrisReviewPlayers,
		},
	})
}

// ------------------------------------------------------------------ кампания и экономика

type reportReq struct {
	Zone     string           `json:"zone"`
	Instance string           `json:"instance"`
	Seq      int64            `json:"seq"`
	Campaign map[string]int64 `json:"campaign"`
	Wheels   map[string]int64 `json:"wheels"`
}

func (s *Server) handleReport(w http.ResponseWriter, r *http.Request) {
	var in reportReq
	if _, ok := readBody(w, r, 64<<10, &in); !ok {
		return
	}
	if !safeIDExpr.MatchString(in.Zone) || !safeIDExpr.MatchString(in.Instance) || in.Seq <= 0 {
		writeErr(w, http.StatusBadRequest, "bad_report")
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	// Ретрай одного и того же батча (таймаут HTTP) не должен удваивать вклад.
	if in.Seq <= s.lastSeq[in.Instance] {
		s.reportsDup++
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "duplicate": true})
		return
	}
	s.lastSeq[in.Instance] = in.Seq
	s.reportsTotal++
	if s.campaign[in.Zone] == nil {
		s.campaign[in.Zone] = map[string]int64{}
	}
	if s.wheels[in.Zone] == nil {
		s.wheels[in.Zone] = map[string]int64{}
	}
	ignored := 0
	for track, pts := range in.Campaign {
		if !knownTracks[track] || pts <= 0 || pts > maxReportPts {
			ignored++
			continue
		}
		s.campaign[in.Zone][track] += pts
	}
	for flow, d := range in.Wheels {
		if !knownFlows[flow] || d > maxReportPts || d < -maxReportPts {
			ignored++
			continue
		}
		s.wheels[in.Zone][flow] += d
	}
	writeJSON(w, http.StatusOK, map[string]any{"ok": true, "ignored": ignored})
}

func (s *Server) handleCampaign(w http.ResponseWriter, _ *http.Request) {
	s.mu.Lock()
	defer s.mu.Unlock()
	byTrack := map[string]int64{}
	byZone := map[string]int64{}
	var total int64
	for zone, tracks := range s.campaign {
		for track, pts := range tracks {
			byTrack[track] += pts
			byZone[zone] += pts
			total += pts
		}
	}
	writeJSON(w, http.StatusOK, map[string]any{"total": total, "by_track": byTrack, "by_zone": byZone})
}

func (s *Server) handleEconomy(w http.ResponseWriter, _ *http.Request) {
	s.mu.Lock()
	defer s.mu.Unlock()
	byFlow := map[string]int64{}
	byZone := map[string]map[string]int64{}
	for zone, flows := range s.wheels {
		byZone[zone] = map[string]int64{}
		for flow, d := range flows {
			byFlow[flow] += d
			byZone[zone][flow] = d
		}
	}
	// faucet/refund/debug приходят положительными, sink — отрицательным; transfer в сумме ≈ 0.
	var net int64
	for _, d := range byFlow {
		net += d
	}
	writeJSON(w, http.StatusOK, map[string]any{"by_flow": byFlow, "by_zone": byZone, "net_wheels": net})
}
