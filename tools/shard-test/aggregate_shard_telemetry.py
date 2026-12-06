#!/usr/bin/env python3
"""Aggregate HOE shard telemetry (Sprint 26 / F4.1, docs/16 §2) and print a verdict.

Inputs (written by UHoeServerTelemetrySubsystem):
  <dir>/*.json            hoe-shard-telemetry/1   per-process reports
  <dir>/sessions/*.json   hoe-session-marker/1    session markers (crash-free sessions, G4 input)

Usage:
  python3 tools/shard-test/aggregate_shard_telemetry.py HOE/Saved/ShardTelemetry [more dirs ...]
  python3 tools/shard-test/aggregate_shard_telemetry.py HOE/Saved/ShardTelemetry --since-minutes 60
  python3 tools/shard-test/aggregate_shard_telemetry.py HOE/Saved/ShardTelemetry --json summary.json
  python3 tools/shard-test/aggregate_shard_telemetry.py --self-test

Server verdict (per dedicated/listen/standalone process):
  achieved tick >= 95% of target, frame p95 <= 115% of budget, hitches (> 2x budget) <= 1% of frames.
  Note: a dedicated server sleeps up to its tick budget, so an idle server shows frame ~= budget by design;
  overload shows up as frame > budget and achieved Hz < target.
Crash-free sessions (G4): clean / all markers > 99%. Run after the processes have exited -
markers of still-running sessions are clean_exit=false until the world closes.
Exit code: 0 = PASS, 1 = FAIL, 2 = no data.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import tempfile

TICK_MIN_RATIO = 0.95
P95_MAX_RATIO = 1.15
HITCH_MAX_PCT = 1.0
CRASH_FREE_MIN_PCT = 99.0
SERVER_ROLES = {"dedicated", "listen", "standalone"}


def _parse_utc(text):
    if not text:
        return None
    text = text.rstrip("Z").split(".")[0]
    try:
        return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def _load(path):
    try:
        with open(path, encoding="utf-8-sig") as handle:
            return json.load(handle)
    except (OSError, ValueError) as exc:
        print("warning: skip %s (%s)" % (path, exc), file=sys.stderr)
        return None


def collect(dirs, since_minutes=None):
    cutoff = None
    if since_minutes:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=since_minutes)
    reports, markers = [], []
    for root in dirs:
        files = [root] if os.path.isfile(root) else glob.glob(os.path.join(root, "*.json")) + glob.glob(
            os.path.join(root, "sessions", "*.json"))
        for path in sorted(files):
            data = _load(path)
            if not isinstance(data, dict):
                continue
            started = _parse_utc(data.get("started_utc"))
            if cutoff and started and started < cutoff:
                continue
            fmt = data.get("format", "")
            if fmt.startswith("hoe-shard-telemetry/"):
                reports.append(data)
            elif fmt.startswith("hoe-session-marker/"):
                markers.append(data)
    return reports, markers


def judge_server(report):
    s = report.get("summary", {})
    target = float(report.get("target_tick_hz") or 30)
    budget = float(report.get("frame_budget_ms") or (1000.0 / target))
    hz = float(s.get("achieved_hz") or 0.0)
    p95 = float(s.get("frame_p95_ms") or 0.0)
    hitch = float(s.get("hitch_pct") or 0.0)
    reasons = []
    if hz < TICK_MIN_RATIO * target:
        reasons.append("tick %.1f < %.1f Hz" % (hz, TICK_MIN_RATIO * target))
    if p95 > P95_MAX_RATIO * budget:
        reasons.append("p95 %.1f > %.1f ms" % (p95, P95_MAX_RATIO * budget))
    if hitch > HITCH_MAX_PCT:
        reasons.append("hitches %.2f%% > %.1f%%" % (hitch, HITCH_MAX_PCT))
    return (not reasons), reasons


def crash_free(markers):
    clean = sum(1 for m in markers if m.get("clean_exit"))
    total = len(markers)
    pct = 100.0 * clean / total if total else None
    return clean, total, pct


def summarize(reports, markers):
    rows, server_ok = [], []
    for r in sorted(reports, key=lambda x: (x.get("role") not in SERVER_ROLES, x.get("tag", ""), x.get("started_utc", ""))):
        s = r.get("summary", {})
        role = r.get("role", "?")
        conns = int(s.get("peak_connections") or 0)
        out_kbps = float(s.get("peak_out_kbps") or 0.0)
        row = {
            "session_id": r.get("session_id"),
            "tag": r.get("tag", "?"),
            "role": role,
            "duration_min": round(float(s.get("duration_min") or 0.0), 1),
            "target_hz": r.get("target_tick_hz"),
            "achieved_hz": round(float(s.get("achieved_hz") or 0.0), 1),
            "frame_p95_ms": round(float(s.get("frame_p95_ms") or 0.0), 1),
            "frame_budget_ms": round(float(r.get("frame_budget_ms") or 0.0), 1),
            "worst_frame_ms": round(float(s.get("worst_frame_ms") or 0.0), 1),
            "hitch_pct": round(float(s.get("hitch_pct") or 0.0), 2),
            "peak_connections": conns,
            "bots": r.get("bots_requested", 0),
            "peak_out_kbps": round(out_kbps, 1),
            "out_kbps_per_client": round(out_kbps / conns, 1) if conns else None,
            "peak_memory_mb": round(float(s.get("peak_memory_mb") or 0.0)),
            "verdict": None,
            "reasons": [],
        }
        if role in SERVER_ROLES:
            ok, reasons = judge_server(r)
            row["verdict"] = "PASS" if ok else "FAIL"
            row["reasons"] = reasons
            server_ok.append(ok)
        rows.append(row)

    clean, total, pct = crash_free(markers)
    crash_ok = None if pct is None else pct > CRASH_FREE_MIN_PCT
    checks = server_ok + ([crash_ok] if crash_ok is not None else [])
    overall = "NO DATA" if not checks else ("PASS" if all(checks) else "FAIL")
    return {
        "generated_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "thresholds": {"tick_min_ratio": TICK_MIN_RATIO, "p95_max_ratio": P95_MAX_RATIO,
                       "hitch_max_pct": HITCH_MAX_PCT, "crash_free_min_pct": CRASH_FREE_MIN_PCT},
        "processes": rows,
        "crash_free": {"clean": clean, "total": total, "pct": None if pct is None else round(pct, 2),
                       "crashed_sessions": [m.get("session_id") for m in markers if not m.get("clean_exit")],
                       "verdict": None if crash_ok is None else ("PASS" if crash_ok else "FAIL")},
        "verdict": overall,
    }


def print_summary(summary):
    print("HOE shard telemetry — %d processes" % len(summary["processes"]))
    header = "%-14s %-10s %6s %11s %13s %7s %6s %5s %10s %9s %7s  %s" % (
        "tag", "role", "min", "Hz/target", "p95/budget", "worst", "hitch%", "conn", "out KB/s", "KB/s/cl", "mem MB", "verdict")
    print(header)
    print("-" * len(header))
    for r in summary["processes"]:
        print("%-14s %-10s %6.1f %5.1f/%-5s %6.1f/%-6.1f %7.1f %6.2f %5d %10.1f %9s %7d  %s" % (
            r["tag"][:14], r["role"], r["duration_min"], r["achieved_hz"], r["target_hz"],
            r["frame_p95_ms"], r["frame_budget_ms"], r["worst_frame_ms"], r["hitch_pct"], r["peak_connections"],
            r["peak_out_kbps"], "-" if r["out_kbps_per_client"] is None else "%.1f" % r["out_kbps_per_client"],
            r["peak_memory_mb"], (r["verdict"] or "client") + ("  (" + "; ".join(r["reasons"]) + ")" if r["reasons"] else "")))
    cf = summary["crash_free"]
    if cf["total"]:
        print("\ncrash-free sessions: %d/%d = %.2f%% (G4 target > %.0f%%) -> %s"
              % (cf["clean"], cf["total"], cf["pct"], CRASH_FREE_MIN_PCT, cf["verdict"]))
        if cf["crashed_sessions"]:
            print("  not closed cleanly: %s" % ", ".join(cf["crashed_sessions"][:10])
                  + (" ..." if len(cf["crashed_sessions"]) > 10 else ""))
    else:
        print("\ncrash-free sessions: no markers")
    print("\nVERDICT: %s" % summary["verdict"])


# ---------------------------------------------------------------- self-test
def _report(tag, role, hz, p95, hitch, conns=0, out_kbps=0.0, target=30):
    return {"format": "hoe-shard-telemetry/1", "session_id": tag + "_s", "tag": tag, "role": role,
            "started_utc": "2026-12-06T10:00:00Z", "target_tick_hz": target, "frame_budget_ms": 1000.0 / target,
            "bots_requested": 300 if role == "dedicated" else 0,
            "summary": {"duration_min": 10.0, "achieved_hz": hz, "frame_p95_ms": p95, "worst_frame_ms": p95 * 3,
                        "hitch_pct": hitch, "peak_connections": conns, "peak_out_kbps": out_kbps, "peak_memory_mb": 2048}}


def _marker(i, clean):
    return {"format": "hoe-session-marker/1", "session_id": "m%03d" % i, "started_utc": "2026-12-06T10:00:00Z",
            "clean_exit": clean}


def _write_case(root, reports, markers):
    os.makedirs(os.path.join(root, "sessions"), exist_ok=True)
    for r in reports:
        json.dump(r, open(os.path.join(root, r["session_id"] + ".json"), "w", encoding="utf-8"))
    for m in markers:
        json.dump(m, open(os.path.join(root, "sessions", m["session_id"] + ".json"), "w", encoding="utf-8"))


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        ok_dir = os.path.join(tmp, "ok")
        _write_case(ok_dir,
                    [_report("zone0", "dedicated", 29.8, 34.0, 0.2, conns=8, out_kbps=320.0),
                     _report("zone0_c0", "client", 120.0, 9.0, 0.0)],
                    [_marker(i, i != 0) for i in range(200)])          # 199/200 = 99.5 %
        s = summarize(*collect([ok_dir]))
        assert s["verdict"] == "PASS", s
        assert s["processes"][0]["out_kbps_per_client"] == 40.0, s["processes"][0]
        assert s["processes"][1]["verdict"] is None  # clients are listed, not judged
        assert s["crash_free"]["pct"] == 99.5 and s["crash_free"]["crashed_sessions"] == ["m000"]

        bad_dir = os.path.join(tmp, "bad")
        _write_case(bad_dir,
                    [_report("zone1", "dedicated", 21.0, 55.0, 4.0, conns=8, out_kbps=500.0)],
                    [_marker(i, i > 2) for i in range(100)])            # 97/100 = 97 %
        s = summarize(*collect([bad_dir]))
        assert s["verdict"] == "FAIL", s
        assert len(s["processes"][0]["reasons"]) == 3, s["processes"][0]["reasons"]
        assert s["crash_free"]["verdict"] == "FAIL"

        edge_dir = os.path.join(tmp, "edge")
        _write_case(edge_dir, [], [_marker(i, i != 0) for i in range(100)])  # exactly 99 % -> FAIL (> 99 %)
        assert summarize(*collect([edge_dir]))["crash_free"]["verdict"] == "FAIL"

        assert summarize(*collect([os.path.join(tmp, "missing")]))["verdict"] == "NO DATA"
    print("self-test OK: PASS case, FAIL case (3 reasons + crash-free 97%), 99% edge, no-data")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="ShardTelemetry dirs or report files")
    parser.add_argument("--since-minutes", type=float, default=None, help="only sessions started in the last N minutes")
    parser.add_argument("--json", dest="json_out", default=None, help="write the summary as JSON")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.paths:
        parser.error("give at least one ShardTelemetry directory (or --self-test)")
    summary = summarize(*collect(args.paths, args.since_minutes))
    print_summary(summary)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, ensure_ascii=False, indent=2)
        print("summary written: %s" % args.json_out)
    return {"PASS": 0, "FAIL": 1}.get(summary["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main())
