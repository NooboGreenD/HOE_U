#!/usr/bin/env python3
"""Aggregate HOE anti-cheat contour 1 telemetry (Sprint 29 / F4.4, docs/16 section 5) and print a verdict.

Input (written by UHoeAntiCheatSubsystem on the server / listen host):
  <dir>/*.jsonl   hoe-anticheat/1   one file per server world session
    type=session   header (thresholds, role, map)
    type=anomaly   one line per anomaly (throttled; "count" = this one + suppressed before it)
    type=summary   cumulative counters (every 60 s "heartbeat", at world end "world_end", hoe.AC.Report "console")

Usage:
  python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat [more dirs/files ...]
  python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat --since-minutes 120
  python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat --expect-synthetic
  python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat --json summary.json
  python3 tools/anticheat/aggregate_anticheat.py --self-test

Verdict (clean playtest = no real cheaters):
  - organic (non-synthetic) hard violations per player-hour <= HARD_MAX_PER_PLAYER_HOUR
    (hard = speed, teleport, fly, harvest_range, interact_range, aim_origin, rejected debug_rpc);
  - soft signals (harvest_rate, rpc_rate, econ_rate) are reported, not judged;
  - with --expect-synthetic: every kind provoked by `hoe.AC.Cheat all` must be detected
    (speed, teleport, harvest_rate, rpc_rate, aim_origin).
Exit code: 0 = PASS, 1 = FAIL, 2 = no data.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import tempfile

HARD_MAX_PER_PLAYER_HOUR = 1.0
MIN_PLAYER_MINUTES = 30.0
HARD_KINDS = {"speed", "teleport", "fly", "harvest_range", "interact_range", "aim_origin"}
SYNTHETIC_EXPECTED = {"speed", "teleport", "harvest_rate", "rpc_rate", "aim_origin"}


def _parse_utc(text):
    if not text:
        return None
    text = text.rstrip("Z").split(".")[0]
    try:
        return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def _files(paths):
    out = []
    for path in paths:
        if os.path.isdir(path):
            out.extend(sorted(glob.glob(os.path.join(path, "*.jsonl"))))
        elif os.path.isfile(path):
            out.append(path)
        else:
            print("warning: no such path %s" % path, file=sys.stderr)
    return out


def load_session(path):
    session = {"file": path, "header": None, "summary": None, "anomalies": []}
    try:
        with open(path, encoding="utf-8-sig") as handle:
            for number, raw in enumerate(handle, 1):
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    line = json.loads(raw)
                except ValueError:
                    print("warning: %s:%d is not JSON" % (path, number), file=sys.stderr)
                    continue
                kind = line.get("type")
                if kind == "session":
                    session["header"] = line
                elif kind == "summary":
                    session["summary"] = line
                elif kind == "anomaly":
                    session["anomalies"].append(line)
    except OSError as exc:
        print("warning: skip %s (%s)" % (path, exc), file=sys.stderr)
        return None
    if session["header"] is None and session["summary"] is None and not session["anomalies"]:
        return None
    return session


def collect(paths, since_minutes=None):
    cutoff = None
    if since_minutes:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=since_minutes)
    sessions = []
    for path in _files(paths):
        session = load_session(path)
        if not session:
            continue
        started = _parse_utc((session["header"] or {}).get("started_utc"))
        if cutoff and started and started < cutoff:
            continue
        sessions.append(session)
    return sessions


def summarize_session(session):
    by_kind, organic_hard, synthetic_kinds, players = {}, 0, set(), {}
    for line in session["anomalies"]:
        count = int(line.get("count", 1) or 1)
        kind = line.get("kind", "unknown")
        by_kind[kind] = by_kind.get(kind, 0) + count
        player = line.get("player", "?")
        players.setdefault(player, {})
        players[player][kind] = players[player].get(kind, 0) + count
        if line.get("synthetic"):
            synthetic_kinds.add(kind)
        elif line.get("severity") == "hard":
            organic_hard += count

    summary = session["summary"] or {}
    if summary:
        # Сводка кумулятивна и учитывает подавленные строки: берём её счётчики, если она есть.
        organic_hard = int(summary.get("hard_violations", organic_hard))
        by_kind = {k: int(v) for k, v in (summary.get("by_kind") or by_kind).items()}
    header = session["header"] or {}
    return {
        "file": session["file"],
        "session_id": header.get("session_id") or summary.get("session_id", ""),
        "role": header.get("role") or summary.get("role", ""),
        "map": header.get("map") or summary.get("map", ""),
        "player_minutes": float(summary.get("player_minutes", 0.0)),
        "duration_min": float(summary.get("duration_min", 0.0)),
        "organic_hard": organic_hard,
        "soft": int(summary.get("soft_events", sum(by_kind.get(k, 0) for k in ("harvest_rate", "rpc_rate", "econ_rate")))),
        "corrections": int(summary.get("corrections", 0)),
        "rejections": int(summary.get("rejections", 0)),
        "by_kind": by_kind,
        "synthetic_kinds": sorted(synthetic_kinds),
        "players": players,
        "closed": summary.get("reason") == "world_end",
    }


def summarize(sessions, expect_synthetic=False):
    rows = [summarize_session(s) for s in sessions]
    player_minutes = sum(r["player_minutes"] for r in rows)
    organic_hard = sum(r["organic_hard"] for r in rows)
    per_hour = organic_hard / (player_minutes / 60.0) if player_minutes > 0 else 0.0
    by_kind = {}
    for row in rows:
        for kind, count in row["by_kind"].items():
            by_kind[kind] = by_kind.get(kind, 0) + count
    synthetic = set()
    for row in rows:
        synthetic.update(row["synthetic_kinds"])

    checks = []
    checks.append({
        "name": "organic hard violations / player-hour <= %.1f" % HARD_MAX_PER_PLAYER_HOUR,
        "value": round(per_hour, 3),
        "pass": per_hour <= HARD_MAX_PER_PLAYER_HOUR,
    })
    checks.append({
        "name": "exposure >= %.0f player-minutes (info)" % MIN_PLAYER_MINUTES,
        "value": round(player_minutes, 1),
        "pass": True,
        "info": player_minutes < MIN_PLAYER_MINUTES and "short session: verdict is indicative only" or "",
    })
    if expect_synthetic:
        missing = sorted(SYNTHETIC_EXPECTED - synthetic)
        checks.append({
            "name": "synthetic cheats detected (%s)" % ", ".join(sorted(SYNTHETIC_EXPECTED)),
            "value": "missing: " + ", ".join(missing) if missing else "all",
            "pass": not missing,
        })
    verdict = all(c["pass"] for c in checks)
    return {
        "sessions": rows,
        "player_minutes": player_minutes,
        "organic_hard": organic_hard,
        "hard_per_player_hour": per_hour,
        "by_kind": by_kind,
        "synthetic_kinds": sorted(synthetic),
        "checks": checks,
        "verdict": "PASS" if verdict else "FAIL",
    }


def print_summary(summary):
    print("HOE anti-cheat contour 1 - %d session(s), %.1f player-minutes" % (len(summary["sessions"]), summary["player_minutes"]))
    for row in summary["sessions"]:
        print("  %-40s %-10s %6.1f pl-min  hard=%d soft=%d corr=%d rej=%d%s" % (
            os.path.basename(row["file"]), row["role"], row["player_minutes"], row["organic_hard"],
            row["soft"], row["corrections"], row["rejections"], "" if row["closed"] else "  (not closed)"))
        for player, kinds in sorted(row["players"].items()):
            print("      %-20s %s" % (player, " ".join("%s=%d" % kv for kv in sorted(kinds.items()))))
    if summary["by_kind"]:
        print("  by kind: " + " ".join("%s=%d" % kv for kv in sorted(summary["by_kind"].items()) if kv[1]))
    if summary["synthetic_kinds"]:
        print("  synthetic detected: " + ", ".join(summary["synthetic_kinds"]))
    for check in summary["checks"]:
        print("  [%s] %s: %s%s" % ("PASS" if check["pass"] else "FAIL", check["name"], check["value"],
                                 (" - " + check["info"]) if check.get("info") else ""))
    print("VERDICT: %s" % summary["verdict"])


# ------------------------------------------------------------------ self-test

def _line(line_type, **fields):
    base = {"format": "hoe-anticheat/1", "type": line_type, "session_id": "S", "utc": "2026-12-05T10:00:00Z", "t_sec": 1.0}
    base.update(fields)
    return json.dumps(base, ensure_ascii=False)


def _anomaly(kind, severity, synthetic=False, count=1, player="Tester"):
    return _line("anomaly", player=player, kind=kind, severity=severity, action="logged",
                 value=1.0, limit=1.0, count=count, synthetic=synthetic)


def _summary(player_minutes, hard, by_kind, soft=0, reason="world_end"):
    return _line("summary", reason=reason, role="listen", map="BorPassazh", duration_min=player_minutes,
                 player_minutes=player_minutes, hard_violations=hard, soft_events=soft,
                 corrections=0, rejections=0, by_kind=by_kind)


def _write(root, name, lines):
    path = os.path.join(root, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


def self_test():
    header = _line("session", role="listen", map="BorPassazh", started_utc="2026-12-05T10:00:00Z")
    failures = []
    with tempfile.TemporaryDirectory() as root:
        clean = os.path.join(root, "clean")
        os.makedirs(clean)
        _write(clean, "a.jsonl", [header, _anomaly("harvest_rate", "soft", count=3),
                                  _anomaly("debug_rpc", "info"),
                                  _summary(60.0, 0, {"harvest_rate": 3, "debug_rpc": 1}, soft=3)])
        result = summarize(collect([clean]))
        if result["verdict"] != "PASS":
            failures.append("clean session must PASS")

        dirty = os.path.join(root, "dirty")
        os.makedirs(dirty)
        _write(dirty, "b.jsonl", [header, _anomaly("speed", "hard", count=4), _anomaly("teleport", "hard"),
                                  _summary(30.0, 5, {"speed": 4, "teleport": 1})])
        result = summarize(collect([dirty]))
        if result["verdict"] != "FAIL" or result["organic_hard"] != 5:
            failures.append("5 hard violations in 30 player-minutes must FAIL (got %s, %d)" % (result["verdict"], result["organic_hard"]))

        synth = os.path.join(root, "synth")
        os.makedirs(synth)
        lines = [header] + [_anomaly(k, "hard" if k in HARD_KINDS else "soft", synthetic=True) for k in sorted(SYNTHETIC_EXPECTED)]
        lines.append(_summary(10.0, 0, {k: 1 for k in SYNTHETIC_EXPECTED}))
        _write(synth, "c.jsonl", lines)
        result = summarize(collect([synth]), expect_synthetic=True)
        if result["verdict"] != "PASS":
            failures.append("synthetic-only session with all kinds must PASS with --expect-synthetic")

        partial = os.path.join(root, "partial")
        os.makedirs(partial)
        _write(partial, "d.jsonl", [header, _anomaly("teleport", "hard", synthetic=True)])  # crash: no summary
        result = summarize(collect([partial]), expect_synthetic=True)
        if result["verdict"] != "FAIL":
            failures.append("missing synthetic kinds must FAIL")
        if result["organic_hard"] != 0:
            failures.append("synthetic lines must not count as organic violations")

        if collect([os.path.join(root, "nothing")]):
            failures.append("missing dir must yield no sessions")

    for failure in failures:
        print("SELF-TEST FAIL: " + failure)
    print("self-test: %s" % ("PASS" if not failures else "FAIL"))
    return 0 if not failures else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="Saved/AntiCheat dirs or .jsonl files")
    parser.add_argument("--since-minutes", type=float, default=None, help="only sessions started in the last N minutes")
    parser.add_argument("--expect-synthetic", action="store_true", help="require detections of `hoe.AC.Cheat all`")
    parser.add_argument("--json", dest="json_out", default=None, help="write the summary as JSON")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.paths:
        parser.error("give at least one Saved/AntiCheat directory (or --self-test)")

    sessions = collect(args.paths, args.since_minutes)
    if not sessions:
        print("no hoe-anticheat/1 sessions found")
        return 2
    summary = summarize(sessions, args.expect_synthetic)
    print_summary(summary)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, ensure_ascii=False, indent=2)
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
