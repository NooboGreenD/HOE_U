// Мок метасервера резонанс-погоды (docs/07 §4, спринт 6).
//
// GET /weather      -> {"state":0|1|2,"ts":...}   0=Покой 1=Тревога 2=Явь
// GET /set?state=N  -> переключить вручную (для плейтеста)
// GET /health       -> "ok"
//
// Запуск: go run main.go            (порт :8080 по умолчанию)
//         go run main.go :9090
// UE: Project Settings -> HOE Combat -> Weather -> Meta Server Url = http://127.0.0.1:8080/weather
package main

import (
	"encoding/json"
	"log"
	"net/http"
	"os"
	"strconv"
	"sync/atomic"
	"time"
)

var state int32 // 0=Покой 1=Тревога 2=Явь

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

func main() {
	addr := ":8080"
	if len(os.Args) > 1 {
		addr = os.Args[1]
	}

	http.HandleFunc("/weather", weatherHandler)
	http.HandleFunc("/set", setHandler)
	http.HandleFunc("/health", func(w http.ResponseWriter, _ *http.Request) { _, _ = w.Write([]byte("ok")) })

	log.Printf("HOE weather mock listening on %s", addr)
	log.Fatal(http.ListenAndServe(addr, nil))
}
