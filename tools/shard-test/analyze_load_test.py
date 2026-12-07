#!/usr/bin/env python3
"""Анализ шард-теста 1–3k CCU (Спринт 31 / F4.6, docs/16 §7.4, QUICKSTART_G4_BETA_GATE).

Читает отчёты телеметрии зон (hoe-shard-telemetry/1, Спринт 26) со всех серверных машин, сводит сэмплы
в общую шкалу времени UTC и считает **одновременный CCU шарда** = сумма подключений всех серверных
процессов в одной минуте. Боты роя (-HoeBots) — отдельная строка «симулированная нагрузка», в CCU не входят.

Лестница ступеней (по умолчанию 250 / 500 / 1000 / 2000 / 3000). Ступень:
  PASS         — CCU >= ступени держался --sustain-min минут подряд, и в этом окне сервера здоровы:
                 доля «здоровых» сэмплов (тик >= 95% цели и кадр p95 <= 115% бюджета) >= --healthy-pct,
                 хитчи <= 1% кадров;
  FAIL         — CCU держался, но сервера не уложились в тик-бюджет;
  NOT_REACHED  — CCU столько не набрал или держал меньше окна.
Итог: наивысшая пройденная ступень. Цель G4 — 1000 (минимум «1–3k»), 3000 — растяжка.

Использование:
  python3 tools/shard-test/analyze_load_test.py HOE/Saved/ShardTelemetry [папки других машин ...]
  python3 tools/shard-test/analyze_load_test.py <dirs> --since-minutes 300 --sustain-min 30 --json load.json
  python3 tools/shard-test/analyze_load_test.py <dirs> --stages 100,250,500 --target 500
  python3 tools/shard-test/analyze_load_test.py --self-test

Коды выхода: 0 = цель достигнута (PASS), 1 = FAIL, 2 = нет данных / цель не достигнута.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import tempfile

SCHEMA = "hoe-load-test/1"
SERVER_ROLES = {"dedicated", "listen"}
DEFAULT_STAGES = (250, 500, 1000, 2000, 3000)
DEFAULT_TARGET = 1000
STRETCH_TARGET = 3000
BUCKET_SEC = 60
TICK_MIN_RATIO = 0.95
P95_MAX_RATIO = 1.15
HITCH_MAX_PCT = 1.0
HEALTHY_MIN_PCT = 95.0
SUSTAIN_MIN = 30.0


def _parse_utc(text):
    if not text:
        return None
    text = str(text).rstrip("Z").split(".")[0]
    try:
        return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def _iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def collect_reports(paths, since_minutes=None):
    """Все отчёты hoe-shard-telemetry/1 (серверы и клиенты) из папок/файлов."""
    cutoff = None
    if since_minutes:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=since_minutes)
    reports = []
    for root in paths:
        files = [root] if os.path.isfile(root) else glob.glob(os.path.join(root, "*.json"))
        for path in sorted(files):
            try:
                with open(path, encoding="utf-8-sig") as handle:
                    data = json.load(handle)
            except (OSError, ValueError) as exc:
                print("warning: пропуск %s (%s)" % (path, exc), file=sys.stderr)
                continue
            if not isinstance(data, dict) or not str(data.get("format", "")).startswith("hoe-shard-telemetry/"):
                continue
            started = _parse_utc(data.get("started_utc"))
            if cutoff and started and started < cutoff:
                continue
            reports.append(data)
    return reports


def build_timeline(reports, bucket_sec=BUCKET_SEC):
    """{bucket_index: {"ccu", "bots", "zones", "samples", "healthy", "frames", "hitches"}} по серверным процессам."""
    per_process = {}
    for rep in reports:
        if rep.get("role") not in SERVER_ROLES:
            continue
        started = _parse_utc(rep.get("started_utc"))
        if not started:
            continue
        target = float(rep.get("target_tick_hz") or 30)
        budget = float(rep.get("frame_budget_ms") or (1000.0 / target))
        key = rep.get("session_id") or ("%s@%s" % (rep.get("tag"), rep.get("started_utc")))
        buckets = per_process.setdefault(key, {})
        base = started.timestamp()
        for s in rep.get("samples") or []:
            b = int((base + float(s.get("t_sec") or 0.0)) // bucket_sec)
            cell = buckets.setdefault(b, {"conn": 0, "samples": 0, "healthy": 0, "frames": 0, "hitches": 0,
                                          "bots": int(rep.get("bots_requested") or 0)})
            cell["conn"] = max(cell["conn"], int(s.get("connections") or 0))
            cell["samples"] += 1
            hz = float(s.get("hz") or 0.0)
            p95 = float(s.get("p95_ms") or 0.0)
            if hz >= TICK_MIN_RATIO * target and p95 <= P95_MAX_RATIO * budget:
                cell["healthy"] += 1
            cell["frames"] += int(s.get("frames") or 0)
            cell["hitches"] += int(s.get("hitches") or 0)

    timeline = {}
    for buckets in per_process.values():
        for b, cell in buckets.items():
            row = timeline.setdefault(b, {"ccu": 0, "bots": 0, "zones": 0, "samples": 0, "healthy": 0,
                                          "frames": 0, "hitches": 0})
            row["ccu"] += cell["conn"]
            row["bots"] += cell["bots"]
            row["zones"] += 1
            for k in ("samples", "healthy", "frames", "hitches"):
                row[k] += cell[k]
    return timeline


def _window_health(timeline, keys):
    samples = sum(timeline[k]["samples"] for k in keys)
    healthy = sum(timeline[k]["healthy"] for k in keys)
    frames = sum(timeline[k]["frames"] for k in keys)
    hitches = sum(timeline[k]["hitches"] for k in keys)
    healthy_pct = 100.0 * healthy / samples if samples else 0.0
    hitch_pct = 100.0 * hitches / frames if frames else 0.0
    return healthy_pct, hitch_pct


def evaluate_stage(timeline, stage, sustain_buckets, healthy_min_pct=HEALTHY_MIN_PCT):
    """Лучшее окно из sustain_buckets подряд идущих минут с CCU >= stage (самое здоровое)."""
    keys = sorted(timeline)
    best = None
    run = []
    held_max = 0
    for k in keys:
        if run and k != run[-1] + 1:
            run = []
        if timeline[k]["ccu"] >= stage:
            run.append(k)
            held_max = max(held_max, len(run))
            if len(run) >= sustain_buckets:
                window = run[-sustain_buckets:]
                healthy_pct, hitch_pct = _window_health(timeline, window)
                score = (healthy_pct, -hitch_pct)
                if best is None or score > best[0]:
                    best = (score, window, healthy_pct, hitch_pct)
        else:
            run = []
    result = {"stage": stage, "held_max_min": held_max, "status": "NOT_REACHED"}
    if best is None:
        return result
    _, window, healthy_pct, hitch_pct = best
    ok = healthy_pct >= healthy_min_pct and hitch_pct <= HITCH_MAX_PCT
    result.update({
        "status": "PASS" if ok else "FAIL",
        "window_start_utc": _iso(window[0] * BUCKET_SEC),
        "window_end_utc": _iso((window[-1] + 1) * BUCKET_SEC),
        "ccu_min_in_window": min(timeline[k]["ccu"] for k in window),
        "zones": max(timeline[k]["zones"] for k in window),
        "bots": max(timeline[k]["bots"] for k in window),
        "healthy_samples_pct": round(healthy_pct, 1),
        "hitch_pct": round(hitch_pct, 2),
    })
    if not ok:
        reasons = []
        if healthy_pct < healthy_min_pct:
            reasons.append("здоровых сэмплов %.1f%% < %.0f%%" % (healthy_pct, healthy_min_pct))
        if hitch_pct > HITCH_MAX_PCT:
            reasons.append("хитчи %.2f%% > %.1f%%" % (hitch_pct, HITCH_MAX_PCT))
        result["reasons"] = reasons
    return result


def analyze(reports, stages=DEFAULT_STAGES, target=DEFAULT_TARGET, sustain_min=SUSTAIN_MIN,
            healthy_min_pct=HEALTHY_MIN_PCT):
    timeline = build_timeline(reports)
    servers = [r for r in reports if r.get("role") in SERVER_ROLES]
    clients = [r for r in reports if r.get("role") == "client"]
    sustain_buckets = max(1, int(round(sustain_min * 60.0 / BUCKET_SEC)))
    stage_rows = [evaluate_stage(timeline, s, sustain_buckets, healthy_min_pct) for s in sorted(set(stages))]
    passed = [r["stage"] for r in stage_rows if r["status"] == "PASS"]
    highest = max(passed) if passed else 0
    peak_key = max(timeline, key=lambda k: timeline[k]["ccu"]) if timeline else None
    peak = timeline[peak_key] if peak_key is not None else None

    if not servers or not timeline:
        verdict = "NO_DATA"
    elif highest >= target:
        verdict = "PASS"
    elif any(r["status"] == "FAIL" and r["stage"] <= target for r in stage_rows):
        verdict = "FAIL"           # нагрузку набрали, но сервера не держат тик-бюджет
    else:
        verdict = "NOT_REACHED"    # не хватило генераторов нагрузки / длительности
    return {
        "format": SCHEMA,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "thresholds": {"bucket_sec": BUCKET_SEC, "sustain_min": sustain_min, "tick_min_ratio": TICK_MIN_RATIO,
                       "p95_max_ratio": P95_MAX_RATIO, "hitch_max_pct": HITCH_MAX_PCT,
                       "healthy_min_pct": healthy_min_pct},
        "target_ccu": target,
        "stretch_ccu": STRETCH_TARGET,
        "server_processes": len(servers),
        "client_processes": len(clients),
        "peak": None if peak is None else {"utc": _iso(peak_key * BUCKET_SEC), "ccu": peak["ccu"],
                                           "zones": peak["zones"], "bots": peak["bots"]},
        "stages": stage_rows,
        "highest_passed_ccu": highest,
        "verdict": verdict,
        "timeline": [{"utc": _iso(k * BUCKET_SEC), "ccu": timeline[k]["ccu"], "zones": timeline[k]["zones"],
                      "bots": timeline[k]["bots"]} for k in sorted(timeline)],
    }


def print_summary(res):
    print("HOE шард-тест CCU — серверных процессов %d, клиентских отчётов %d"
          % (res["server_processes"], res["client_processes"]))
    if res["peak"]:
        p = res["peak"]
        print("Пик: %d CCU в %s (зон %d, ботов роя %d — в CCU не входят)" % (p["ccu"], p["utc"], p["zones"], p["bots"]))
    print("Окно удержания: %.0f мин; здоровые сэмплы >= %.0f%%, хитчи <= %.1f%%"
          % (res["thresholds"]["sustain_min"], res["thresholds"]["healthy_min_pct"], HITCH_MAX_PCT))
    for r in res["stages"]:
        line = "  ступень %5d CCU: %-11s держали макс. %d мин" % (r["stage"], r["status"], r["held_max_min"])
        if r["status"] != "NOT_REACHED":
            line += " | окно %s..%s, зон %d, здоровых %.1f%%, хитчи %.2f%%" % (
                r["window_start_utc"], r["window_end_utc"], r["zones"], r["healthy_samples_pct"], r["hitch_pct"])
        if r.get("reasons"):
            line += " (" + "; ".join(r["reasons"]) + ")"
        print(line)
    print("Наивысшая пройденная ступень: %d CCU (цель G4 %d, растяжка %d)"
          % (res["highest_passed_ccu"], res["target_ccu"], res["stretch_ccu"]))
    print("VERDICT: %s" % res["verdict"])


# ---------------------------------------------------------------- self-test
def synthetic_report(tag, start_utc, conn_by_min, bots=200, hz=30.0, p95=33.0, target=30, hitches=0, role="dedicated"):
    """Отчёт зоны: conn_by_min[i] подключений в i-ю минуту (12 сэмплов по 5 с на минуту)."""
    samples = []
    for minute, conn in enumerate(conn_by_min):
        for j in range(12):
            samples.append({"t_sec": minute * 60 + j * 5 + 2.5, "frames": 150, "hz": hz, "p95_ms": p95,
                            "hitches": hitches, "connections": conn})
    return {"format": "hoe-shard-telemetry/1", "session_id": tag + "_" + start_utc, "tag": tag, "role": role,
            "started_utc": start_utc, "target_tick_hz": target, "frame_budget_ms": 1000.0 / target,
            "bots_requested": bots, "samples": samples,
            "summary": {"duration_min": float(len(conn_by_min)), "achieved_hz": hz, "frame_p95_ms": p95,
                        "worst_frame_ms": p95 * 2, "hitch_pct": 0.0, "peak_connections": max(conn_by_min or [0]),
                        "peak_out_kbps": 0.0, "peak_memory_mb": 4096}}


def ladder(minutes_per_step, steps):
    out = []
    for value in steps:
        out.extend([value] * minutes_per_step)
    return out


def self_test():
    start = "2026-12-06T10:00:00.000Z"
    # 4 зоны, ступени по 35 мин: 63 -> 125 -> 250 -> 300 на зону (252 / 500 / 1000 / 1200 CCU)
    good = [synthetic_report("zone%d" % z, start, ladder(35, [63, 125, 250, 300])) for z in range(4)]
    res = analyze(good)
    assert res["verdict"] == "PASS", res["stages"]
    assert res["highest_passed_ccu"] == 1000, res["highest_passed_ccu"]
    assert res["peak"]["ccu"] == 1200 and res["peak"]["bots"] == 800, res["peak"]
    assert [r["status"] for r in res["stages"]] == ["PASS", "PASS", "PASS", "NOT_REACHED", "NOT_REACHED"]

    # перегруз: на 1000 CCU тик проседает -> FAIL на ступени цели
    bad = [synthetic_report("zone%d" % z, start, ladder(35, [63, 125, 250]), hz=21.0, p95=55.0) for z in range(4)]
    res = analyze(bad)
    assert res["verdict"] == "FAIL", res
    assert res["stages"][2]["status"] == "FAIL" and res["stages"][2]["reasons"], res["stages"][2]

    # держали 1000 только 20 мин -> NOT_REACHED
    short = [synthetic_report("zone%d" % z, start, ladder(20, [125, 250])) for z in range(4)]
    res = analyze(short)
    assert res["verdict"] == "NOT_REACHED" and res["highest_passed_ccu"] == 500, res["stages"]
    assert res["stages"][2]["held_max_min"] == 20, res["stages"][2]

    # зоны стартовали в разное время: сумма считается по общей шкале UTC, а не по t_sec процесса
    a = synthetic_report("zoneA", "2026-12-06T10:00:00Z", [500] * 40)
    b = synthetic_report("zoneB", "2026-12-06T10:10:00Z", [500] * 40)
    res = analyze([a, b], stages=(1000,), target=1000)
    assert res["stages"][0]["held_max_min"] == 30 and res["verdict"] == "PASS", res["stages"]

    # клиенты не считаются в CCU, хитчи > 1% валят ступень
    cl = synthetic_report("zone0_c0", start, [0] * 40, role="client")
    hz = synthetic_report("zone0", start, [1000] * 40, hitches=3)   # 3/150 = 2%
    res = analyze([cl, hz], stages=(1000,), target=1000)
    assert res["client_processes"] == 1 and res["verdict"] == "FAIL", res

    assert analyze([])["verdict"] == "NO_DATA"

    with tempfile.TemporaryDirectory() as tmp:
        for rep in good:
            with open(os.path.join(tmp, rep["tag"] + ".json"), "w", encoding="utf-8") as handle:
                json.dump(rep, handle)
        assert analyze(collect_reports([tmp]))["highest_passed_ccu"] == 1000
    print("self-test OK: лестница до 1000 PASS, перегруз FAIL, короткое удержание, рассинхрон старта зон, хитчи, нет данных")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="папки Saved/ShardTelemetry (со всех серверных машин) или отчёты")
    parser.add_argument("--since-minutes", type=float, default=None)
    parser.add_argument("--stages", default=",".join(str(s) for s in DEFAULT_STAGES), help="ступени CCU через запятую")
    parser.add_argument("--target", type=int, default=DEFAULT_TARGET, help="ступень, нужная для PASS (G4: 1000)")
    parser.add_argument("--sustain-min", type=float, default=SUSTAIN_MIN, help="сколько минут держать ступень")
    parser.add_argument("--healthy-pct", type=float, default=HEALTHY_MIN_PCT)
    parser.add_argument("--json", dest="json_out", default=None, help="записать сводку hoe-load-test/1")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.paths:
        parser.error("укажите хотя бы одну папку ShardTelemetry (или --self-test)")
    stages = [int(x) for x in args.stages.split(",") if x.strip()]
    res = analyze(collect_reports(args.paths, args.since_minutes), stages=stages, target=args.target,
                  sustain_min=args.sustain_min, healthy_min_pct=args.healthy_pct)
    print_summary(res)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(res, handle, ensure_ascii=False, indent=2)
        print("сводка записана: %s" % args.json_out)
    return {"PASS": 0, "FAIL": 1}.get(res["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main())
