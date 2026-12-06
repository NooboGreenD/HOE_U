// Мок метасервера Резонанс-погоды и Persistence-сервиса (docs/05 §3, §5, docs/07 §4, спринты 6, 16).
//
// GET  /weather                        -> {"state":0|1|2,"ts":...}   0=Покой 1=Тревога 2=Явь
// GET  /set?state=N                    -> переключить фазу вручную
// POST /persistence/character          -> сохранить JSONB-снапшот персонажа (ключ slot_slug)
// GET  /persistence/character?slot=... -> прочитать сохранённый снапшот персонажа (или список слотов)
// POST /persistence/region             -> сохранить снапшот экономики региона «Пепельный бор»
// GET  /persistence/region              -> прочитать снапшот региона
// GET  /health                         -> "ok"
//
// Запуск: go run main.go            (порт :8080 по умолчанию)
//         go run main.go :9090
// UE: Project Settings -> HOE Combat:
//   Weather -> Meta Server Url          = http://127.0.0.1:8080/weather
//   Persistence -> PersistenceServerUrl = http://127.0.0.1:8080
package main

import (
	"encoding/json"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

var (
	state        int32 // 0=Покой 1=Тревога 2=Явь
	persistMu    sync.RWMutex
	charStore    = make(map[string]json.RawMessage)
	regionSnap   json.RawMessage
	safeSlugExpr = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)
)

func dataDir() string {
	dir := filepath.Join(os.TempDir(), "hoe-metaserver-data")
	_ = os.MkdirAll(dir, 0o755)
	return dir
}

func weatherHandler(w http.ResponseWriter, r *http.Request) {
	resp := map[string]any{
		"state": atomic.LoadInt32(&state),
		"ts":    time.Now().UnixMilli(),
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(resp)
}

func setHandler(w http.ResponseWriter, r *http.Request) {
	n, err := strconv.Atoi(r.URL.Query().Get("state"))
	if err != nil || n < 0 || n > 2 {
		http.Error(w, "state must be 0..2", http.StatusBadRequest)
		return
	}
	atomic.StoreInt32(&state, int32(n))
	weatherHandler(w, r)
}

func characterPersistenceHandler(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")

	if r.Method == http.MethodPost {
		body, err := io.ReadAll(io.LimitReader(r.Body, 4<<20))
		if err != nil {
			http.Error(w, `{"error":"read_failed"}`, http.StatusBadRequest)
			return
		}
		var meta struct {
			SlotSlug string `json:"slot_slug"`
		}
		if err := json.Unmarshal(body, &meta); err != nil {
			http.Error(w, `{"error":"invalid_json"}`, http.StatusBadRequest)
			return
		}
		if !safeSlugExpr.MatchString(meta.SlotSlug) {
			meta.SlotSlug = "Resonator_1"
		}

		persistMu.Lock()
		charStore[meta.SlotSlug] = append(json.RawMessage(nil), body...)
		persistMu.Unlock()

		_ = os.WriteFile(filepath.Join(dataDir(), "char_"+meta.SlotSlug+".json"), body, 0o644)
		log.Printf("[PERSISTENCE] Сохранён персонаж %s (%d байт)", meta.SlotSlug, len(body))
		_, _ = w.Write([]byte(`{"ok":true}`))
		return
	}

	slot := r.URL.Query().Get("slot")
	persistMu.RLock()
	defer persistMu.RUnlock()

	if slot == "" {
		slots := make([]string, 0, len(charStore))
		for k := range charStore {
			slots = append(slots, k)
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"slots": slots})
		return
	}

	raw, ok := charStore[slot]
	if !ok {
		http.Error(w, `{"error":"not_found"}`, http.StatusNotFound)
		return
	}
	_, _ = w.Write(raw)
}

func regionPersistenceHandler(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")

	if r.Method == http.MethodPost {
		body, err := io.ReadAll(io.LimitReader(r.Body, 8<<20))
		if err != nil || !json.Valid(body) {
			http.Error(w, `{"error":"invalid_json"}`, http.StatusBadRequest)
			return
		}
		persistMu.Lock()
		regionSnap = append(json.RawMessage(nil), body...)
		persistMu.Unlock()

		_ = os.WriteFile(filepath.Join(dataDir(), "region_ashwood.json"), body, 0o644)
		log.Printf("[PERSISTENCE] Сохранён регион Ashwood (%d байт)", len(body))
		_, _ = w.Write([]byte(`{"ok":true}`))
		return
	}

	persistMu.RLock()
	raw := regionSnap
	persistMu.RUnlock()
	if len(raw) == 0 {
		http.Error(w, `{"error":"not_found"}`, http.StatusNotFound)
		return
	}
	_, _ = w.Write(raw)
}

func main() {
	addr := ":8080"
	if len(os.Args) > 1 {
		addr = os.Args[1]
	}

	http.HandleFunc("/weather", weatherHandler)
	http.HandleFunc("/set", setHandler)
	http.HandleFunc("/persistence/character", characterPersistenceHandler)
	http.HandleFunc("/persistence/region", regionPersistenceHandler)
	http.HandleFunc("/health", func(w http.ResponseWriter, _ *http.Request) { _, _ = w.Write([]byte("ok")) })

	log.Printf("HOE metaserver + persistence mock listening on %s (data: %s)", addr, dataDir())
	log.Fatal(http.ListenAndServe(addr, nil))
}
