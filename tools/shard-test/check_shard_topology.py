#!/usr/bin/env python3
"""Проверка прогона топологии шарда (Спринт 30 / F4.5, docs/16 §6, QUICKSTART_SHARD_TOPOLOGY).

Читает /shard/stats (+ /campaign, /economy, /shard/zones) метасервера tools/metaserver и выносит вердикт:

  PASS, если
    * живых зон >= --min-zones (по умолчанию 2);
    * handoff начато >= --min-handoffs (иначе «нет данных», exit 2);
    * доля завершённых handoff >= --min-completion (0.99): claimed / (begun - superseded - pending);
    * повторных claim (replay) нет — каждый снапшот применён ровно один раз (--allow-replay для синтетики);
    * p95 «токен -> claim» <= --max-p95-ms (5000 мс: загрузка карты клиентом входит в окно).
  Отдельно печатается Iris-гейт: пик реальных клиентов шарда против порога (по умолчанию 20).

Коды выхода: 0 = PASS, 1 = FAIL, 2 = нет данных (метасервер недоступен или handoff не было).

Примеры:
  python tools/shard-test/check_shard_topology.py
  python tools/shard-test/check_shard_topology.py --url http://127.0.0.1:8080 --min-handoffs 20
  python tools/shard-test/check_shard_topology.py --stats-file stats.json
  python tools/shard-test/check_shard_topology.py --self-test
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any


def fetch(url: str, timeout: float = 3.0) -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 (локальный мок)
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def evaluate(stats: dict[str, Any], *, min_zones: int = 2, min_handoffs: int = 1, min_completion: float = 0.99,
             max_p95_ms: int = 5000, allow_replay: bool = False) -> tuple[int, list[str]]:
    """Вернуть (exit_code, строки отчёта)."""
    lines: list[str] = []
    fails: list[str] = []
    h = stats.get("handoff", {}) or {}
    lat = stats.get("latency_ms", {}) or {}
    players = stats.get("players", {}) or {}

    begun = int(h.get("begun", 0))
    claimed = int(h.get("claimed", 0))
    superseded = int(h.get("superseded", 0))
    pending = int(stats.get("pending", 0))
    expired = int(h.get("expired", 0))
    replay = int(h.get("rejected_replay", 0))
    mismatch = int(h.get("rejected_mismatch", 0))
    offline = int(h.get("target_offline", 0))
    zones_alive = int(stats.get("zones_alive", 0))

    lines.append(f"Зон живых: {zones_alive} из {stats.get('zones_total', '?')}")
    lines.append(f"Handoff: начато {begun} · принято {claimed} · просрочено {expired} · вытеснено {superseded} · "
                 f"в полёте {pending} · отказ «зона недоступна» {offline}")
    lines.append(f"Отклонено: replay {replay} · чужая зона/игрок {mismatch} · неизвестный токен {h.get('rejected_unknown', 0)}")
    lines.append(f"Латентность токен->claim: p50 {lat.get('p50', 0)} мс · p95 {lat.get('p95', 0)} мс · max {lat.get('max', 0)} мс "
                 f"(n={lat.get('n', 0)})")

    if zones_alive < min_zones:
        fails.append(f"живых зон {zones_alive} < {min_zones}")
    if begun < min_handoffs:
        lines.append(f"НЕТ ДАННЫХ: handoff начато {begun} < {min_handoffs} (пройдите границу или запустите с -PingPongSec)")
        return (1 if fails else 2), lines + [f"FAIL: {f}" for f in fails]

    denom = max(1, begun - superseded - pending)
    completion = claimed / denom
    lines.append(f"Завершено: {completion:.1%} (порог {min_completion:.0%})")
    if completion < min_completion:
        fails.append(f"доля завершённых handoff {completion:.1%} < {min_completion:.0%}")
    if replay > 0 and not allow_replay:
        fails.append(f"повторный claim токена: {replay} (снапшот пытались применить дважды)")
    if int(lat.get("p95", 0)) > max_p95_ms:
        fails.append(f"p95 {lat.get('p95')} мс > {max_p95_ms} мс")

    if players:
        due = bool(players.get("iris_review_due"))
        lines.append(f"Iris-гейт: клиентов сейчас {players.get('now', 0)}, пик {players.get('peak', 0)}, порог "
                     f"{players.get('iris_threshold', 20)} -> {'ПОРА ПЕРЕСМОТРЕТЬ (QUICKSTART_IRIS Шаги 1–3)' if due else 'рано'}")

    if fails:
        return 1, lines + [f"FAIL: {f}" for f in fails]
    return 0, lines + ["PASS"]


def summarize_extra(campaign: dict[str, Any] | None, economy: dict[str, Any] | None,
                    zones: dict[str, Any] | None) -> list[str]:
    out: list[str] = []
    if zones:
        for z in zones.get("zones", []):
            out.append(f"  зона {z.get('zone')}: {z.get('host')}:{z.get('port')} X∈[{z.get('min_x')}; {z.get('max_x')}) "
                       f"игроков {z.get('players')} {'живая' if z.get('alive') else 'МОЛЧИТ'}"
                       f"{' · владелец региона' if z.get('region_owner') else ''} · рестартов {z.get('restarts', 0)}")
    if campaign:
        out.append(f"Кампания шарда: {campaign.get('total', 0)} очков · по зонам {campaign.get('by_zone', {})} · "
                   f"по трекам {campaign.get('by_track', {})}")
    if economy:
        out.append(f"Экономика региона: потоки {economy.get('by_flow', {})} · нетто {economy.get('net_wheels', 0)} колёс")
    return out


def self_test() -> int:
    ok_stats = {
        "zones_alive": 2, "zones_total": 2, "pending": 0,
        "handoff": {"begun": 40, "claimed": 40, "expired": 0, "superseded": 0, "rejected_replay": 0},
        "latency_ms": {"p50": 900, "p95": 2100, "max": 3000, "n": 40},
        "players": {"now": 4, "peak": 4, "iris_threshold": 20, "iris_review_due": False},
    }
    cases = [
        ("clean", ok_stats, {}, 0),
        ("one zone", {**ok_stats, "zones_alive": 1}, {}, 1),
        ("no handoffs", {**ok_stats, "handoff": {"begun": 0}}, {}, 2),
        ("lost tokens", {**ok_stats, "handoff": {"begun": 40, "claimed": 30, "expired": 10}}, {}, 1),
        ("superseded ok", {**ok_stats, "handoff": {"begun": 41, "claimed": 40, "superseded": 1}}, {}, 0),
        ("replay", {**ok_stats, "handoff": {"begun": 40, "claimed": 40, "rejected_replay": 1}}, {}, 1),
        ("replay allowed", {**ok_stats, "handoff": {"begun": 40, "claimed": 40, "rejected_replay": 1}}, {"allow_replay": True}, 0),
        ("slow", {**ok_stats, "latency_ms": {"p95": 9000}}, {}, 1),
    ]
    failed = 0
    for name, stats, kw, want in cases:
        got, _ = evaluate(stats, **kw)
        status = "ok" if got == want else "FAIL"
        failed += got != want
        print(f"[self-test] {name}: exit {got} (ожидалось {want}) {status}")
    print("SELF-TEST PASS" if failed == 0 else f"SELF-TEST FAIL ({failed})")
    return 0 if failed == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:8080", help="базовый URL метасервера")
    ap.add_argument("--stats-file", help="вместо HTTP взять сохранённый JSON /shard/stats")
    ap.add_argument("--min-zones", type=int, default=2)
    ap.add_argument("--min-handoffs", type=int, default=1)
    ap.add_argument("--min-completion", type=float, default=0.99)
    ap.add_argument("--max-p95-ms", type=int, default=5000)
    ap.add_argument("--allow-replay", action="store_true", help="допустить replay (синтетические тесты анти-дюпа)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    base = args.url.rstrip("/")
    if args.stats_file:
        with open(args.stats_file, encoding="utf-8") as fh:
            stats = json.load(fh)
        extra: list[str] = []
    else:
        stats = fetch(base + "/shard/stats")
        if stats is None:
            print(f"НЕТ ДАННЫХ: метасервер {base} недоступен (cd tools/metaserver && go run .)")
            return 2
        extra = summarize_extra(fetch(base + "/campaign"), fetch(base + "/economy"), fetch(base + "/shard/zones"))

    code, lines = evaluate(stats, min_zones=args.min_zones, min_handoffs=args.min_handoffs,
                           min_completion=args.min_completion, max_p95_ms=args.max_p95_ms,
                           allow_replay=args.allow_replay)
    print("# Топология шарда — сводка (Спринт 30 / F4.5)")
    for line in extra + lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
