#!/usr/bin/env python3
"""Сводный бета-гейт G4 «Звёздного Тлена» (Спринт 31 / F4.6, docs/16 §7, docs/07 §8).

Собирает в один `latest_g4_beta_gate.json` вердикты инструментов фазы F4 по данным ЗБТ со всех машин:

  критерий            обязателен   источник                                   порог (по умолчанию)
  crash_free          да           Saved/ShardTelemetry/sessions (Спринт 26)  > 99% чистых сессий, >= 100 сессий
  tick_budget         да           Saved/ShardTelemetry/*.json (Спринт 26)    каждый сервер >= 5 мин: тик >= 95%,
                                                                              p95 <= 115% бюджета, хитчи <= 1%
  load_ccu            да           те же отчёты, analyze_load_test.py         ступень 1000 CCU 30 мин без перегруза
  retention           да           Saved/PlaytestMetrics/tester_cohort*.json  D1 >= 35%, D7 >= 15% (когорта >= 20)
  economy_inflation   да           Saved/EconomyLedger (Спринт 27)            сток/кран 0.90–1.10 (инфляция ±10%)
  economy_integrity   да           там же                                     0 дюпов/дрейфов
  anticheat           нет          Saved/AntiCheat (Спринт 29)                органика hard <= 1 / игроко-час
  handoff             нет          /shard/stats метасервера (Спринт 30)       >= 99% handoff, replay 0

Итог: FAIL — провален хоть один обязательный критерий; INCOMPLETE — обязательные не провалены, но по
части не хватает данных; PASS — все обязательные PASS (= гейт G4 пройден, docs/07 §8).

Использование (папки — с каждой машины ЗБТ, собранные в одно место; по умолчанию — HOE/Saved/*):
  python3 tools/beta-gate/build_g4_beta_gate.py
  python3 tools/beta-gate/build_g4_beta_gate.py --telemetry D:/zbt/srv1/ShardTelemetry D:/zbt/srv2/ShardTelemetry \\
      --econ D:/zbt/srv1/EconomyLedger --metrics D:/zbt/testers --anticheat D:/zbt/srv1/AntiCheat \\
      --shard-stats stats.json --since-minutes 10080
  python3 tools/beta-gate/build_g4_beta_gate.py --self-test

Пишет <out>/latest_g4_beta_gate.json и историю <out>/history/g4_beta_gate_<UTC>.json (out = HOE/Saved/BetaGate).
Коды выхода: 0 = PASS, 1 = FAIL, 2 = INCOMPLETE.
"""
import argparse
import datetime as dt
import glob
import importlib.util
import json
import os
import shutil
import statistics
import sys
import tempfile

SCHEMA = "hoe-g4-beta-gate/1"
GATE_ID = "G4_Beta_Stability"
TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(TOOLS_DIR)

DEFAULTS = {
    "crash_free_min_pct": 99.0,
    "min_sessions": 100,
    "min_process_minutes": 5.0,
    "ccu_target": 1000,
    "ccu_sustain_min": 30.0,
    "d1_min_pct": 35.0,
    "d7_min_pct": 15.0,
    "min_cohort": 20,
}
REQUIRED = ("crash_free", "tick_budget", "load_ccu", "retention", "economy_inflation", "economy_integrity")
OPTIONAL = ("anticheat", "handoff")


def _load_tool(rel_path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS_DIR, rel_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shard = _load_tool("shard-test/aggregate_shard_telemetry.py", "hoe_shard_telemetry")
load = _load_tool("shard-test/analyze_load_test.py", "hoe_load_test")
econ = _load_tool("economy/aggregate_econ_ledger.py", "hoe_econ_ledger")
anticheat = _load_tool("anticheat/aggregate_anticheat.py", "hoe_anticheat")
topology = _load_tool("shard-test/check_shard_topology.py", "hoe_shard_topology")


def _now_utc():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def _criterion(status, required, value=None, target=None, details=None, note=None):
    out = {"status": status, "required": required, "value": value, "target": target}
    if details is not None:
        out["details"] = details
    if note:
        out["note"] = note
    return out


# ----------------------------------------------------------------- crash-free / tick budget
def judge_crash_free(markers, th):
    by_role = {}
    for m in markers:
        role = m.get("role") or "?"
        row = by_role.setdefault(role, {"clean": 0, "total": 0})
        row["total"] += 1
        row["clean"] += 1 if m.get("clean_exit") else 0
    clean, total, pct = shard.crash_free(markers)
    details = {"clean": clean, "total": total, "by_role": by_role,
               "crashed_sessions": [m.get("session_id") for m in markers if not m.get("clean_exit")][:50]}
    target = "> %.0f%% (>= %d сессий)" % (th["crash_free_min_pct"], th["min_sessions"])
    if total == 0:
        return _criterion("NO_DATA", True, None, target, details)
    value = round(pct, 2)
    if pct <= th["crash_free_min_pct"]:
        return _criterion("FAIL", True, value, target, details)       # провал виден и на малой выборке
    if total < th["min_sessions"]:
        return _criterion("INSUFFICIENT_DATA", True, value, target, details,
                          "сессий %d < %d: при 99%% один крэш на сотню сессий решает вердикт" % (total, th["min_sessions"]))
    return _criterion("PASS", True, value, target, details)


def judge_tick_budget(reports, th):
    rows, fails = [], 0
    for rep in reports:
        if rep.get("role") not in shard.SERVER_ROLES:
            continue
        minutes = float((rep.get("summary") or {}).get("duration_min") or 0.0)
        if minutes < th["min_process_minutes"]:
            continue
        ok, reasons = shard.judge_server(rep)
        fails += 0 if ok else 1
        s = rep.get("summary") or {}
        rows.append({"tag": rep.get("tag"), "session_id": rep.get("session_id"), "minutes": round(minutes, 1),
                     "achieved_hz": s.get("achieved_hz"), "target_hz": rep.get("target_tick_hz"),
                     "frame_p95_ms": s.get("frame_p95_ms"), "hitch_pct": s.get("hitch_pct"),
                     "peak_connections": s.get("peak_connections"), "pass": ok, "reasons": reasons})
    target = "все серверы >= %.0f мин: тик >= 95%%, p95 <= 115%% бюджета, хитчи <= 1%%" % th["min_process_minutes"]
    if not rows:
        return _criterion("NO_DATA", True, None, target, {"servers": []})
    value = "%d/%d серверов в бюджете" % (len(rows) - fails, len(rows))
    return _criterion("PASS" if fails == 0 else "FAIL", True, value, target, {"servers": rows})


def judge_load(reports, th, load_json=None):
    if load_json:
        res = load_json
    else:
        res = load.analyze(reports, target=th["ccu_target"], sustain_min=th["ccu_sustain_min"])
    status = {"PASS": "PASS", "FAIL": "FAIL", "NOT_REACHED": "NOT_REACHED"}.get(res.get("verdict"), "NO_DATA")
    details = {k: res.get(k) for k in ("peak", "stages", "highest_passed_ccu", "server_processes", "client_processes")}
    target = "ступень %d CCU %.0f мин в тик-бюджете (растяжка %d)" % (
        th["ccu_target"], th["ccu_sustain_min"], load.STRETCH_TARGET)
    return _criterion(status, True, res.get("highest_passed_ccu"), target, details)


# ----------------------------------------------------------------- retention
def _date(text):
    try:
        return dt.date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def load_cohort(paths):
    """Профили тестеров из tester_cohort*.json; ключ — tester_uuid (иначе слот). Дни объединяются."""
    files = []
    for path in paths:
        if os.path.isdir(path):
            files.extend(glob.glob(os.path.join(path, "tester_cohort*.json")))
            files.extend(glob.glob(os.path.join(path, "*", "tester_cohort*.json")))
        elif os.path.isfile(path):
            files.append(path)
    testers = {}
    for path in sorted(set(files)):
        try:
            with open(path, encoding="utf-8-sig") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as exc:
            print("warning: пропуск %s (%s)" % (path, exc), file=sys.stderr)
            continue
        if not isinstance(data, dict):
            continue
        for slot, prof in data.items():
            if not isinstance(prof, dict):
                continue
            key = prof.get("tester_uuid") or slot
            days = {d for d in (_date(x) for x in prof.get("active_days_utc") or []) if d}
            first = _date(prof.get("first_seen_utc"))
            last = _date(prof.get("last_seen_utc"))
            row = testers.setdefault(key, {"days": set(), "first": None, "last": None, "legacy": True,
                                           "d1_flag": False, "durations": []})
            row["days"] |= days
            row["legacy"] = row["legacy"] and not days
            for d in (first, last):
                if d:
                    row["days"].add(d)
            if first and (row["first"] is None or first < row["first"]):
                row["first"] = first
            if last and (row["last"] is None or last > row["last"]):
                row["last"] = last
            row["d1_flag"] = row["d1_flag"] or bool(prof.get("d1_retained"))
            row["durations"].extend(float(x) for x in prof.get("session_durations_min") or [] if x is not None)
    return testers


def compute_retention(testers, as_of):
    """Классические D1/D7: вернулся ровно на день first+N. Для профилей без active_days_utc (до Спринта 31)
    D1 — по флагу d1_retained, D7 — по last_seen >= first+7 (скользящее, помечено legacy)."""
    out = {"cohort": len(testers), "legacy_profiles": 0}
    for n in (1, 7):
        eligible = retained = 0
        for t in testers.values():
            first = t["first"] or (min(t["days"]) if t["days"] else None)
            if first is None or first + dt.timedelta(days=n) > as_of:
                continue
            eligible += 1
            if t["legacy"]:
                hit = t["d1_flag"] if n == 1 else bool(t["last"] and t["last"] >= first + dt.timedelta(days=n))
            else:
                hit = (first + dt.timedelta(days=n)) in t["days"]
            retained += 1 if hit else 0
        out["d%d" % n] = {"eligible": eligible, "retained": retained,
                          "pct": round(100.0 * retained / eligible, 1) if eligible else None}
    out["legacy_profiles"] = sum(1 for t in testers.values() if t["legacy"])
    durations = [d for t in testers.values() for d in t["durations"]]
    out["median_session_min"] = round(statistics.median(durations), 1) if durations else None
    return out


def judge_retention(testers, th, as_of):
    ret = compute_retention(testers, as_of)
    ret["as_of"] = as_of.isoformat()
    target = "D1 >= %.0f%%, D7 >= %.0f%% (когорта >= %d)" % (th["d1_min_pct"], th["d7_min_pct"], th["min_cohort"])
    if not testers:
        return _criterion("NO_DATA", True, None, target, ret)
    d1, d7 = ret["d1"], ret["d7"]
    value = "D1 %s%% (%d/%d), D7 %s%% (%d/%d)" % (d1["pct"], d1["retained"], d1["eligible"],
                                                 d7["pct"], d7["retained"], d7["eligible"])
    fails = []
    if d1["pct"] is not None and d1["eligible"] >= th["min_cohort"] and d1["pct"] < th["d1_min_pct"]:
        fails.append("D1")
    if d7["pct"] is not None and d7["eligible"] >= th["min_cohort"] and d7["pct"] < th["d7_min_pct"]:
        fails.append("D7")
    if fails:
        return _criterion("FAIL", True, value, target, ret, "ниже порога: " + ", ".join(fails))
    if d1["eligible"] < th["min_cohort"] or d7["eligible"] < th["min_cohort"]:
        return _criterion("INSUFFICIENT_DATA", True, value, target, ret,
                          "D7 считается только по тестерам, пришедшим >= 7 дней назад: ЗБТ должен идти >= 8 дней")
    return _criterion("PASS", True, value, target, ret, "порог D7 — допущение Спринта 31, подтвердить с продюсером")


# ----------------------------------------------------------------- economy / anticheat / handoff
def judge_economy(sessions):
    if not sessions:
        nd = _criterion("NO_DATA", True, None, None, None)
        return dict(nd, target="сток/кран 0.90–1.10"), dict(nd, target="0 нарушений")
    s = econ.summarize(sessions)       # tx_id разных зон шарда независимы -> без --global-tx-ids
    infl_status = {"PASS": "PASS", "FAIL": "FAIL"}.get(s["balance"], "INSUFFICIENT_DATA")
    inflation = _criterion(infl_status, True, s["inflation_proxy_pct"], "инфляция ±10%% (сток/кран %.2f–%.2f)"
                           % (econ.RATIO_MIN, econ.RATIO_MAX),
                           {"sink_to_faucet_ratio": s["sink_to_faucet_ratio"], "faucet_total": s["faucet_total"],
                            "sink_total": s["sink_total"], "refund_total": s["refund_total"],
                            "player_hours": s["player_hours"], "faucet_per_player_hour": s["faucet_per_player_hour"],
                            "sink_per_player_hour": s["sink_per_player_hour"], "sessions": s["sessions"]},
                           None if infl_status != "INSUFFICIENT_DATA" else "кранов < %d колёс" % econ.MIN_FAUCET)
    integrity = _criterion(s["integrity"], True, len(s["violations"]), "0 нарушений",
                           {"violations": s["violations"][:50], "protections": s["protections"],
                            "dupe_tests": s["dupe_tests"], "warnings": s["warnings"][:20]})
    return inflation, integrity


def judge_anticheat(sessions):
    target = "органика hard <= %.1f / игроко-час" % anticheat.HARD_MAX_PER_PLAYER_HOUR
    if not sessions:
        return _criterion("NO_DATA", False, None, target)
    s = anticheat.summarize(sessions)
    return _criterion(s["verdict"], False, round(s["hard_per_player_hour"], 3), target,
                      {"player_minutes": round(s["player_minutes"], 1), "organic_hard": s["organic_hard"],
                       "by_kind": s["by_kind"]})


def judge_handoff(stats, min_handoffs):
    target = ">= 99%% handoff завершено, replay 0, p95 <= 5 с (>= %d handoff)" % min_handoffs
    if not stats:
        return _criterion("NO_DATA", False, None, target)
    code, lines = topology.evaluate(stats, min_handoffs=min_handoffs)
    status = {0: "PASS", 1: "FAIL"}.get(code, "NO_DATA")
    return _criterion(status, False, (stats.get("handoff") or {}).get("claimed"), target, {"report": lines})


# ----------------------------------------------------------------- gate
def build_gate(telemetry_dirs, econ_dirs, metrics_dirs, anticheat_dirs, shard_stats=None, load_json=None,
               since_minutes=None, as_of=None, thresholds=None, min_handoffs=20, inputs=None):
    th = dict(DEFAULTS)
    th.update(thresholds or {})
    as_of = as_of or _now_utc().date()
    reports, markers = shard.collect(telemetry_dirs, since_minutes) if telemetry_dirs else ([], [])
    infl, integ = judge_economy(econ.collect(econ_dirs, since_minutes) if econ_dirs else [])
    criteria = {
        "crash_free": judge_crash_free(markers, th),
        "tick_budget": judge_tick_budget(reports, th),
        "load_ccu": judge_load(reports, th, load_json),
        "retention": judge_retention(load_cohort(metrics_dirs or []), th, as_of),
        "economy_inflation": infl,
        "economy_integrity": integ,
        "anticheat": judge_anticheat(anticheat.collect(anticheat_dirs, since_minutes) if anticheat_dirs else []),
        "handoff": judge_handoff(shard_stats, min_handoffs),
    }
    failed = [k for k in REQUIRED if criteria[k]["status"] == "FAIL"]
    missing = [k for k in REQUIRED if criteria[k]["status"] != "PASS" and k not in failed]
    warnings = [k for k in OPTIONAL if criteria[k]["status"] == "FAIL"]
    verdict = "FAIL" if failed else ("INCOMPLETE" if missing else "PASS")
    return {
        "format": SCHEMA,
        "gate_id": GATE_ID,
        "generated_utc": _now_utc().isoformat().replace("+00:00", "Z"),
        "as_of_utc_date": as_of.isoformat(),
        "since_minutes": since_minutes,
        "inputs": inputs or {},
        "thresholds": th,
        "criteria": criteria,
        "failed": failed,
        "missing_data": missing,
        "optional_warnings": warnings,
        "verdict": verdict,
        "g4_passed": verdict == "PASS",
    }


STATUS_RU = {"PASS": "PASS", "FAIL": "FAIL", "NO_DATA": "нет данных", "INSUFFICIENT_DATA": "мало данных",
             "NOT_REACHED": "не набрано"}


def print_gate(gate):
    print("Бета-гейт G4 (%s), на %s" % (gate["gate_id"], gate["as_of_utc_date"]))
    for name in REQUIRED + OPTIONAL:
        c = gate["criteria"][name]
        flag = "*" if c["required"] else " "
        line = " %s %-18s %-12s %s" % (flag, name, STATUS_RU.get(c["status"], c["status"]),
                                       "" if c["value"] is None else c["value"])
        if c.get("target"):
            line += "   [цель: %s]" % c["target"]
        if c.get("note"):
            line += "  — " + c["note"]
        print(line)
    print(" * обязательный критерий")
    if gate["failed"]:
        print("Провалено: " + ", ".join(gate["failed"]))
    if gate["missing_data"]:
        print("Не хватает данных: " + ", ".join(gate["missing_data"]))
    if gate["optional_warnings"]:
        print("Предупреждения (необязательные): " + ", ".join(gate["optional_warnings"]))
    print("VERDICT G4: %s" % gate["verdict"])


def write_gate(gate, out_dir):
    os.makedirs(os.path.join(out_dir, "history"), exist_ok=True)
    latest = os.path.join(out_dir, "latest_g4_beta_gate.json")
    with open(latest, "w", encoding="utf-8") as handle:
        json.dump(gate, handle, ensure_ascii=False, indent=2)
    stamp = gate["generated_utc"].replace(":", "").replace("-", "").rstrip("Z")
    shutil.copyfile(latest, os.path.join(out_dir, "history", "g4_beta_gate_%s.json" % stamp))
    return latest


# ----------------------------------------------------------------- self-test
def _write_cohort(root, testers):
    os.makedirs(root, exist_ok=True)
    data = {}
    for i, (first, days) in enumerate(testers):
        data["Resonator_%d" % i] = {"tester_uuid": "u%04d" % i, "first_seen_utc": first, "last_seen_utc": max(days),
                                    "active_days_utc": days, "total_sessions": len(days),
                                    "session_durations_min": [55.0] * len(days), "d1_retained": len(days) > 1}
    with open(os.path.join(root, "tester_cohort.json"), "w", encoding="utf-8") as handle:
        json.dump(data, handle)


def _write_load(root, per_zone, zones=4, minutes=35, hz=30.0, p95=33.0):
    os.makedirs(root, exist_ok=True)
    for z in range(zones):
        rep = load.synthetic_report("zone%d" % z, "2026-12-06T10:00:00.000Z", [per_zone] * minutes, hz=hz, p95=p95)
        rep["summary"]["duration_min"] = float(minutes)
        with open(os.path.join(root, rep["tag"] + ".json"), "w", encoding="utf-8") as handle:
            json.dump(rep, handle)


def self_test():
    as_of = dt.date(2026, 12, 20)
    good_days = ["2026-12-01", "2026-12-02", "2026-12-08"]          # D1 и D7
    d1_only = ["2026-12-01", "2026-12-02"]
    with tempfile.TemporaryDirectory() as tmp:
        tel, eco, met, ac = (os.path.join(tmp, x) for x in ("tel", "eco", "met", "ac"))
        _write_load(tel, 250)                                           # 4 x 250 = 1000 CCU, 35 мин
        shard._write_case(tel, [], [shard._marker(i, i != 0) for i in range(200)])   # 199/200 = 99.5%
        os.makedirs(eco)
        econ._clean_session(eco, "20261206_100000_aaaa").save()       # сток/кран 0.95
        econ._clean_session(eco, "20261206_110000_bbbb", tx_base=2000).save()
        _write_cohort(met, [("2026-12-01", good_days)] * 12 + [("2026-12-01", d1_only)] * 10
                      + [("2026-12-01", ["2026-12-01"])] * 18)          # D1 22/40 = 55%, D7 12/40 = 30%
        os.makedirs(ac)
        anticheat._write(ac, "a.jsonl", [anticheat._line("session", role="dedicated", started_utc="2026-12-06T10:00:00Z"),
                                         anticheat._summary(600.0, 0, {})])
        stats = {"zones_alive": 2, "zones_total": 2, "pending": 0,
                 "handoff": {"begun": 40, "claimed": 40}, "latency_ms": {"p95": 2100}}

        gate = build_gate([tel], [eco], [met], [ac], shard_stats=stats, as_of=as_of)
        crit = gate["criteria"]
        assert gate["verdict"] == "PASS", json.dumps({k: v["status"] for k, v in crit.items()})
        assert crit["crash_free"]["value"] == 99.5
        assert crit["load_ccu"]["value"] == 1000
        assert crit["retention"]["details"]["d1"]["pct"] == 55.0 and crit["retention"]["details"]["d7"]["pct"] == 30.0
        assert crit["economy_inflation"]["status"] == "PASS" and crit["handoff"]["status"] == "PASS"
        out = write_gate(gate, os.path.join(tmp, "out"))
        assert json.load(open(out, encoding="utf-8"))["g4_passed"] is True
        assert len(glob.glob(os.path.join(tmp, "out", "history", "*.json"))) == 1

        # крэши: 97/100 -> FAIL всего гейта, даже при остальных PASS
        tel2 = os.path.join(tmp, "tel2")
        _write_load(tel2, 250)
        shard._write_case(tel2, [], [shard._marker(i, i > 2) for i in range(100)])
        gate = build_gate([tel2], [eco], [met], [ac], as_of=as_of)
        assert gate["verdict"] == "FAIL" and gate["failed"] == ["crash_free"], gate["failed"]
        assert gate["criteria"]["handoff"]["status"] == "NO_DATA"      # необязательный: не влияет

        # перегруз сервера: тик-бюджет и CCU FAIL
        tel3 = os.path.join(tmp, "tel3")
        _write_load(tel3, 250, hz=20.0, p95=60.0)
        shard._write_case(tel3, [], [shard._marker(i, True) for i in range(150)])
        gate = build_gate([tel3], [eco], [met], [ac], as_of=as_of)
        assert set(gate["failed"]) == {"tick_budget", "load_ccu"}, gate["failed"]

        # мало сессий и молодая когорта -> INCOMPLETE; пусто -> INCOMPLETE с NO_DATA
        tel4 = os.path.join(tmp, "tel4")
        _write_load(tel4, 250)
        shard._write_case(tel4, [], [shard._marker(i, True) for i in range(30)])
        gate = build_gate([tel4], [eco], [met], [ac], as_of=dt.date(2026, 12, 5))
        assert gate["verdict"] == "INCOMPLETE", gate
        assert set(gate["missing_data"]) == {"crash_free", "retention"}, gate["missing_data"]
        gate = build_gate([], [], [], [])
        assert gate["verdict"] == "INCOMPLETE" and len(gate["missing_data"]) == len(REQUIRED)

        # инфляция: кранов много, стоков мало -> FAIL экономики
        eco2 = os.path.join(tmp, "eco2")
        os.makedirs(eco2)
        econ._clean_session(eco2, "20261206_100000_cccc", faucet=1000, sink=200).save()
        gate = build_gate([tel], [eco2], [met], [ac], as_of=as_of)
        assert gate["failed"] == ["economy_inflation"], gate["failed"]

        # retention ниже порога и legacy-профили (без active_days_utc)
        met2 = os.path.join(tmp, "met2")
        _write_cohort(met2, [("2026-12-01", d1_only)] * 5 + [("2026-12-01", ["2026-12-01"])] * 20)
        gate = build_gate([tel], [eco], [met2], [ac], as_of=as_of)
        assert gate["failed"] == ["retention"], gate["failed"]
        legacy = {"t%d" % i: {"tester_uuid": "L%d" % i, "first_seen_utc": "2026-12-01",
                              "last_seen_utc": "2026-12-09" if i < 5 else "2026-12-01", "d1_retained": i < 10}
                  for i in range(25)}
        met3 = os.path.join(tmp, "met3")
        os.makedirs(met3)
        json.dump(legacy, open(os.path.join(met3, "tester_cohort_machine2.json"), "w", encoding="utf-8"))
        ret = compute_retention(load_cohort([met3]), as_of)
        assert ret["legacy_profiles"] == 25 and ret["d1"]["pct"] == 40.0 and ret["d7"]["pct"] == 20.0, ret

        # один тестер на двух машинах (тот же uuid) — дни объединяются
        m_a, m_b = os.path.join(tmp, "ma"), os.path.join(tmp, "mb")
        _write_cohort(m_a, [("2026-12-01", ["2026-12-01"])])
        _write_cohort(m_b, [("2026-12-01", ["2026-12-08"])])
        ret = compute_retention(load_cohort([m_a, m_b]), as_of)
        assert ret["cohort"] == 1 and ret["d7"]["retained"] == 1, ret
    print("self-test OK: PASS, крэши FAIL, перегруз FAIL (тик + CCU), INCOMPLETE (мало сессий / молодая когорта / пусто), "
          "инфляция FAIL, retention FAIL, legacy-профили, слияние когорты с двух машин")
    return 0


def main(argv=None):
    saved = os.path.join(REPO_ROOT, "HOE", "Saved")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--telemetry", nargs="*", default=None, help="папки ShardTelemetry (все машины)")
    parser.add_argument("--econ", nargs="*", default=None, help="папки EconomyLedger")
    parser.add_argument("--metrics", nargs="*", default=None, help="папки PlaytestMetrics / файлы tester_cohort*.json")
    parser.add_argument("--anticheat", nargs="*", default=None, help="папки AntiCheat")
    parser.add_argument("--shard-stats", default=None, help="сохранённый JSON /shard/stats метасервера")
    parser.add_argument("--metaserver", default=None, help="URL метасервера (взять /shard/stats вживую)")
    parser.add_argument("--load-json", default=None, help="готовая сводка analyze_load_test.py --json")
    parser.add_argument("--since-minutes", type=float, default=None, help="только сессии за последние N минут")
    parser.add_argument("--as-of", default=None, help="дата среза retention YYYY-MM-DD (по умолчанию сегодня UTC)")
    parser.add_argument("--ccu-target", type=int, default=DEFAULTS["ccu_target"])
    parser.add_argument("--ccu-sustain-min", type=float, default=DEFAULTS["ccu_sustain_min"])
    parser.add_argument("--min-sessions", type=int, default=DEFAULTS["min_sessions"])
    parser.add_argument("--min-cohort", type=int, default=DEFAULTS["min_cohort"])
    parser.add_argument("--d1", type=float, default=DEFAULTS["d1_min_pct"], help="порог D1, %%")
    parser.add_argument("--d7", type=float, default=DEFAULTS["d7_min_pct"], help="порог D7, %%")
    parser.add_argument("--min-handoffs", type=int, default=20)
    parser.add_argument("--out", default=os.path.join(saved, "BetaGate"), help="куда писать latest_g4_beta_gate.json")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()

    telemetry = args.telemetry if args.telemetry is not None else [os.path.join(saved, "ShardTelemetry")]
    econ_dirs = args.econ if args.econ is not None else [os.path.join(saved, "EconomyLedger")]
    metrics = args.metrics if args.metrics is not None else [os.path.join(saved, "PlaytestMetrics")]
    ac_dirs = args.anticheat if args.anticheat is not None else [os.path.join(saved, "AntiCheat")]
    stats = None
    if args.shard_stats:
        with open(args.shard_stats, encoding="utf-8-sig") as handle:
            stats = json.load(handle)
    elif args.metaserver:
        stats = topology.fetch(args.metaserver.rstrip("/") + "/shard/stats")
    load_json = None
    if args.load_json:
        with open(args.load_json, encoding="utf-8-sig") as handle:
            load_json = json.load(handle)
    as_of = dt.date.fromisoformat(args.as_of) if args.as_of else None
    thresholds = {"ccu_target": args.ccu_target, "ccu_sustain_min": args.ccu_sustain_min,
                  "min_sessions": args.min_sessions, "min_cohort": args.min_cohort,
                  "d1_min_pct": args.d1, "d7_min_pct": args.d7}
    inputs = {"telemetry": telemetry, "econ": econ_dirs, "metrics": metrics, "anticheat": ac_dirs,
              "shard_stats": args.shard_stats or args.metaserver, "load_json": args.load_json}

    gate = build_gate(telemetry, econ_dirs, metrics, ac_dirs, shard_stats=stats, load_json=load_json,
                      since_minutes=args.since_minutes, as_of=as_of, thresholds=thresholds,
                      min_handoffs=args.min_handoffs, inputs=inputs)
    print_gate(gate)
    print("Отчёт: %s" % write_gate(gate, args.out))
    return {"PASS": 0, "FAIL": 1}.get(gate["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main())
