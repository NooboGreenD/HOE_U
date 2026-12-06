// Метасервер-мок HOE (Спринт 30 / F4.5, docs/16 §6, docs/05 §2–3) — надмножество tools/weather-mock.
//
// Совместимые эндпоинты (спринты 6, 16):
//
//	GET  /weather                        -> {"state":0|1|2,"ts":...}
//	GET  /set?state=N                    -> переключить фазу погоды
//	POST /persistence/character          -> JSONB-снапшот персонажа (ключ slot_slug)
//	GET  /persistence/character?slot=... -> снапшот или список слотов
//	POST /persistence/region             -> снапшот экономики региона (пишет только зона-владелец)
//	GET  /persistence/region             -> снапшот региона
//	GET  /health                         -> "ok"
//
// Топология шарда (Спринт 30):
//
//	POST /shard/register   {zone,instance,host,port,min_x,max_x,players,region_owner} — регистрация + heartbeat
//	GET  /shard/zones      -> реестр зон-процессов (alive = heartbeat свежее -zone-ttl)
//	POST /handoff/begin    {player_id,from_zone,to_zone,snapshot,arrival} -> {token,host,port,expires_ms}
//	POST /handoff/claim    {token,zone,player_id} -> {snapshot,arrival,latency_ms} (одноразово, TTL -token-ttl)
//	POST /shard/report     {zone,instance,seq,campaign:{track:pts},wheels:{flow:delta}} — батч кампании и экономики
//	GET  /campaign         -> общий прогресс кампании шарда (по трекам и зонам)
//	GET  /economy          -> сводка потоков колёс региона (по потокам и зонам)
//	GET  /shard/stats      -> счётчики handoff (begun/claimed/expired/replay...), латентность p50/p95/max,
//	                          игроки шарда сейчас/пик и флаг iris_review_due (порог -iris-review-players)
//
// Запуск:  go run .                       (порт :8080)
//
//	go run . -addr :9090 -token-ttl 60s -zone-ttl 15s
package main

import (
	"flag"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"time"
)

func main() {
	addr := flag.String("addr", ":8080", "адрес HTTP")
	dataDir := flag.String("data", filepath.Join(os.TempDir(), "hoe-metaserver-data"), "каталог снапшотов (пусто = только память)")
	tokenTTL := flag.Duration("token-ttl", 60*time.Second, "время жизни токена handoff")
	zoneTTL := flag.Duration("zone-ttl", 15*time.Second, "зона считается живой, пока heartbeat свежее этого")
	irisPlayers := flag.Int("iris-review-players", 20, "порог реальных клиентов шарда для пересмотра Iris")
	flag.Parse()
	// Обратная совместимость с weather-mock: `go run . :9090`.
	if flag.NArg() > 0 {
		*addr = flag.Arg(0)
	}

	srv := NewServer(Config{DataDir: *dataDir, TokenTTL: *tokenTTL, ZoneTTL: *zoneTTL, IrisReviewPlayers: *irisPlayers})
	log.Printf("HOE metaserver (shard topology, Sprint 30) listening on %s (data: %s, token-ttl %s, zone-ttl %s)",
		*addr, *dataDir, *tokenTTL, *zoneTTL)
	log.Fatal(http.ListenAndServe(*addr, srv.Handler()))
}
