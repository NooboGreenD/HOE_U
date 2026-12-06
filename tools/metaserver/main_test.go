package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"
	"time"
)

type fakeClock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *fakeClock) Now() time.Time      { c.mu.Lock(); defer c.mu.Unlock(); return c.t }
func (c *fakeClock) Add(d time.Duration) { c.mu.Lock(); c.t = c.t.Add(d); c.mu.Unlock() }

func newTestServer(t *testing.T) (*Server, *fakeClock, http.Handler) {
	t.Helper()
	clk := &fakeClock{t: time.Date(2026, 12, 5, 12, 0, 0, 0, time.UTC)}
	s := NewServer(Config{DataDir: "", TokenTTL: 60 * time.Second, ZoneTTL: 15 * time.Second, Now: clk.Now})
	return s, clk, s.Handler()
}

func do(t *testing.T, h http.Handler, method, path string, body any) (int, map[string]any) {
	t.Helper()
	var rd *bytes.Reader
	if body != nil {
		raw, _ := json.Marshal(body)
		rd = bytes.NewReader(raw)
	} else {
		rd = bytes.NewReader(nil)
	}
	req := httptest.NewRequest(method, path, rd)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	out := map[string]any{}
	_ = json.Unmarshal(rec.Body.Bytes(), &out)
	return rec.Code, out
}

func register(t *testing.T, h http.Handler, zone string, port int, minX, maxX float64) {
	t.Helper()
	code, _ := do(t, h, "POST", "/shard/register", map[string]any{
		"zone": zone, "instance": zone + "-i1", "host": "127.0.0.1", "port": port, "min_x": minX, "max_x": maxX,
	})
	if code != 200 {
		t.Fatalf("register %s: code %d", zone, code)
	}
}

func begin(t *testing.T, h http.Handler, player, from, to string) (int, map[string]any) {
	return do(t, h, "POST", "/handoff/begin", map[string]any{
		"player_id": player, "from_zone": from, "to_zone": to,
		"snapshot": map[string]any{"schema": "hoe_character_v1", "slot_slug": "Player_" + player, "wheels": 120},
		"arrival":  map[string]any{"x": 2400, "y": 0, "z": 100, "yaw": 0},
	})
}

func TestLegacyWeatherAndHealth(t *testing.T) {
	_, _, h := newTestServer(t)
	if code, out := do(t, h, "GET", "/set?state=2", nil); code != 200 || out["state"].(float64) != 2 {
		t.Fatalf("set weather: %d %v", code, out)
	}
	if _, out := do(t, h, "GET", "/weather", nil); out["state"].(float64) != 2 {
		t.Fatalf("weather not persisted: %v", out)
	}
	if code, _ := do(t, h, "GET", "/set?state=7", nil); code != 400 {
		t.Fatalf("bad weather state accepted")
	}
	req := httptest.NewRequest("GET", "/health", nil)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Body.String() != "ok" {
		t.Fatalf("health: %q", rec.Body.String())
	}
}

func TestLegacyPersistenceRoundTrip(t *testing.T) {
	_, _, h := newTestServer(t)
	if code, _ := do(t, h, "POST", "/persistence/character", map[string]any{"slot_slug": "Player_p1", "wheels": 5}); code != 200 {
		t.Fatalf("post character: %d", code)
	}
	code, out := do(t, h, "GET", "/persistence/character?slot=Player_p1", nil)
	if code != 200 || out["wheels"].(float64) != 5 {
		t.Fatalf("get character: %d %v", code, out)
	}
	if code, _ := do(t, h, "GET", "/persistence/character?slot=nobody", nil); code != 404 {
		t.Fatalf("missing slot should 404")
	}
	if code, _ := do(t, h, "GET", "/persistence/region", nil); code != 404 {
		t.Fatalf("empty region should 404")
	}
}

func TestHandoffHappyPathAndReplay(t *testing.T) {
	s, clk, h := newTestServer(t)
	register(t, h, "West", 7777, -1e6, 1800)
	register(t, h, "East", 7778, 1800, 1e6)

	code, out := begin(t, h, "p1", "West", "East")
	if code != 200 || out["port"].(float64) != 7778 {
		t.Fatalf("begin: %d %v", code, out)
	}
	token := out["token"].(string)
	clk.Add(1200 * time.Millisecond)

	code, out = do(t, h, "POST", "/handoff/claim", map[string]any{"token": token, "zone": "East", "player_id": "p1"})
	if code != 200 {
		t.Fatalf("claim: %d %v", code, out)
	}
	snap := out["snapshot"].(map[string]any)
	if snap["wheels"].(float64) != 120 || out["latency_ms"].(float64) != 1200 {
		t.Fatalf("claim payload: %v", out)
	}
	// Повторный claim того же токена — дюп снапшота, должен быть отклонён.
	if code, _ := do(t, h, "POST", "/handoff/claim", map[string]any{"token": token, "zone": "East", "player_id": "p1"}); code != 409 {
		t.Fatalf("replay must be 409, got %d", code)
	}
	if s.stats.Claimed != 1 || s.stats.RejectedReplay != 1 || s.owners["p1"] != "East" {
		t.Fatalf("stats: %+v owners %v", s.stats, s.owners)
	}
}

func TestHandoffTargetOffline(t *testing.T) {
	s, clk, h := newTestServer(t)
	register(t, h, "West", 7777, -1e6, 1800)
	if code, out := begin(t, h, "p1", "West", "East"); code != 409 || out["error"] != "target_offline" {
		t.Fatalf("unknown target: %d %v", code, out)
	}
	register(t, h, "East", 7778, 1800, 1e6)
	clk.Add(16 * time.Second) // heartbeat East протух
	register(t, h, "West", 7777, -1e6, 1800)
	if code, _ := begin(t, h, "p1", "West", "East"); code != 409 {
		t.Fatalf("stale target must be offline")
	}
	if s.stats.TargetOffline != 2 || s.stats.Begun != 0 {
		t.Fatalf("stats: %+v", s.stats)
	}
}

func TestHandoffExpiryAndMismatch(t *testing.T) {
	s, clk, h := newTestServer(t)
	register(t, h, "West", 7777, -1e6, 1800)
	register(t, h, "East", 7778, 1800, 1e6)

	_, out := begin(t, h, "p1", "West", "East")
	token := out["token"].(string)
	if code, _ := do(t, h, "POST", "/handoff/claim", map[string]any{"token": token, "zone": "West", "player_id": "p1"}); code != 403 {
		t.Fatalf("wrong zone must be 403")
	}
	if code, _ := do(t, h, "POST", "/handoff/claim", map[string]any{"token": token, "zone": "East", "player_id": "p2"}); code != 403 {
		t.Fatalf("wrong player must be 403")
	}
	clk.Add(61 * time.Second)
	if code, out := do(t, h, "POST", "/handoff/claim", map[string]any{"token": token, "zone": "East", "player_id": "p1"}); code != 410 || out["error"] != "expired" {
		t.Fatalf("expired: %d %v", code, out)
	}
	if code, _ := do(t, h, "POST", "/handoff/claim", map[string]any{"token": "deadbeef", "zone": "East"}); code != 404 {
		t.Fatalf("unknown token must be 404")
	}
	if s.stats.Expired != 1 || s.stats.RejectedMismatch != 2 || s.stats.RejectedUnknown != 1 {
		t.Fatalf("stats: %+v", s.stats)
	}
}

func TestHandoffSupersede(t *testing.T) {
	s, _, h := newTestServer(t)
	register(t, h, "West", 7777, -1e6, 1800)
	register(t, h, "East", 7778, 1800, 1e6)
	_, a := begin(t, h, "p1", "West", "East")
	_, b := begin(t, h, "p1", "West", "East")
	if code, out := do(t, h, "POST", "/handoff/claim", map[string]any{"token": a["token"], "zone": "East"}); code != 410 || out["error"] != "superseded" {
		t.Fatalf("old token must be superseded: %d %v", code, out)
	}
	if code, _ := do(t, h, "POST", "/handoff/claim", map[string]any{"token": b["token"], "zone": "East"}); code != 200 {
		t.Fatalf("new token must work")
	}
	if s.stats.Superseded != 1 || s.stats.Claimed != 1 {
		t.Fatalf("stats: %+v", s.stats)
	}
}

func TestHandoffValidation(t *testing.T) {
	_, _, h := newTestServer(t)
	register(t, h, "East", 7778, 1800, 1e6)
	if code, _ := do(t, h, "POST", "/handoff/begin", map[string]any{"player_id": "p 1", "from_zone": "West", "to_zone": "East", "snapshot": map[string]any{}}); code != 400 {
		t.Fatalf("bad player id accepted")
	}
	if code, _ := do(t, h, "POST", "/handoff/begin", map[string]any{"player_id": "p1", "from_zone": "East", "to_zone": "East", "snapshot": map[string]any{}}); code != 400 {
		t.Fatalf("same zone accepted")
	}
	if code, _ := do(t, h, "POST", "/handoff/begin", map[string]any{"player_id": "p1", "from_zone": "West", "to_zone": "East"}); code != 400 {
		t.Fatalf("missing snapshot accepted")
	}
	if code, _ := do(t, h, "GET", "/handoff/begin", nil); code != 405 {
		t.Fatalf("GET begin must be 405")
	}
}

func TestReportAggregationAndDedup(t *testing.T) {
	_, _, h := newTestServer(t)
	rep := func(zone, inst string, seq int64, camp, wheels map[string]int64) int {
		code, _ := do(t, h, "POST", "/shard/report", map[string]any{"zone": zone, "instance": inst, "seq": seq, "campaign": camp, "wheels": wheels})
		return code
	}
	rep("West", "w1", 1, map[string]int64{"CraftAndLine": 30, "Bogus": 5}, map[string]int64{"faucet": 200, "sink": -80})
	rep("East", "e1", 1, map[string]int64{"CombatAndSeam": 92}, map[string]int64{"faucet": 50, "sink": -20})
	rep("West", "w1", 1, map[string]int64{"CraftAndLine": 30}, nil) // ретрай того же seq
	rep("West", "w1", 2, map[string]int64{"CraftAndLine": 10, "CombatAndSeam": -4}, nil)

	_, camp := do(t, h, "GET", "/campaign", nil)
	if camp["total"].(float64) != 132 {
		t.Fatalf("campaign total: %v", camp)
	}
	if camp["by_zone"].(map[string]any)["West"].(float64) != 40 {
		t.Fatalf("campaign by zone: %v", camp)
	}
	_, econ := do(t, h, "GET", "/economy", nil)
	if econ["net_wheels"].(float64) != 150 {
		t.Fatalf("economy net: %v", econ)
	}
	_, stats := do(t, h, "GET", "/shard/stats", nil)
	r := stats["reports"].(map[string]any)
	if r["accepted"].(float64) != 3 || r["duplicate"].(float64) != 1 {
		t.Fatalf("report counters: %v", r)
	}
	if code := rep("West", "", 3, nil, nil); code != 400 {
		t.Fatalf("report without instance accepted")
	}
}

func TestZonesRegistryRestarts(t *testing.T) {
	_, clk, h := newTestServer(t)
	register(t, h, "West", 7777, -1e6, 1800)
	do(t, h, "POST", "/shard/register", map[string]any{"zone": "West", "instance": "West-i2", "port": 7777, "min_x": -1e6, "max_x": 1800})
	clk.Add(20 * time.Second)
	register(t, h, "East", 7778, 1800, 1e6)
	_, out := do(t, h, "GET", "/shard/zones", nil)
	zones := out["zones"].([]any)
	if len(zones) != 2 {
		t.Fatalf("zones: %v", zones)
	}
	west := zones[0].(map[string]any)
	east := zones[1].(map[string]any)
	if west["zone"] != "West" || west["alive"] != false || west["restarts"].(float64) != 1 || east["alive"] != true {
		t.Fatalf("registry: %v", zones)
	}
	if code, _ := do(t, h, "POST", "/shard/register", map[string]any{"zone": "X", "port": 0}); code != 400 {
		t.Fatalf("port 0 accepted")
	}
}

func TestDiskReload(t *testing.T) {
	dir := t.TempDir()
	s1 := NewServer(Config{DataDir: dir})
	h1 := s1.Handler()
	do(t, h1, "POST", "/persistence/character", map[string]any{"slot_slug": "Player_p9", "wheels": 9})
	do(t, h1, "POST", "/persistence/region", map[string]any{"schema": "hoe_region_v1"})
	s2 := NewServer(Config{DataDir: dir})
	if _, ok := s2.chars["Player_p9"]; !ok || len(s2.region) == 0 {
		t.Fatalf("reload failed: chars=%v region=%d", s2.chars, len(s2.region))
	}
}

func TestPercentile(t *testing.T) {
	v := []int64{100, 200, 300, 400, 5000}
	if percentile(v, 0.5) != 300 || percentile(v, 0.95) != 5000 || percentile(nil, 0.5) != 0 {
		t.Fatalf("percentile")
	}
}

func TestIrisReviewGate(t *testing.T) {
	_, clk, h := newTestServer(t)
	reg := func(zone string, port, players int) {
		do(t, h, "POST", "/shard/register", map[string]any{"zone": zone, "instance": zone + "-i1", "port": port, "players": players})
	}
	reg("West", 7777, 12)
	reg("East", 7778, 7)
	_, st := do(t, h, "GET", "/shard/stats", nil)
	p := st["players"].(map[string]any)
	if p["now"].(float64) != 19 || p["iris_review_due"] != false {
		t.Fatalf("19 players must not trigger: %v", p)
	}
	reg("East", 7778, 9)
	clk.Add(16 * time.Second) // обе зоны протухли: now = 0, но пик остаётся
	_, st = do(t, h, "GET", "/shard/stats", nil)
	p = st["players"].(map[string]any)
	if p["now"].(float64) != 0 || p["peak"].(float64) != 21 || p["iris_review_due"] != true {
		t.Fatalf("peak 21 must trigger: %v", p)
	}
}
