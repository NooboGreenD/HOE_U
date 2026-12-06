#!/usr/bin/env python3
"""Aggregate HOE economy ledgers (Sprint 27 / F4.2, docs/16 §3) and print a verdict.

Input: JSONL files written by UHoeEconomyLedgerSubsystem (schema hoe-econ-ledger/1),
one line per event, default location HOE/Saved/EconomyLedger/<YYYYMMDD_HHMMSS>_<guid8>.jsonl.

Usage:
  python3 tools/economy/aggregate_econ_ledger.py HOE/Saved/EconomyLedger
  python3 tools/economy/aggregate_econ_ledger.py HOE/Saved/EconomyLedger --since-minutes 120
  python3 tools/economy/aggregate_econ_ledger.py HOE/Saved/EconomyLedger --json summary.json
  python3 tools/economy/aggregate_econ_ledger.py HOE/Saved/EconomyLedger --integrity-only
  python3 tools/economy/aggregate_econ_ledger.py --self-test

Integrity verdict (any violation = FAIL; these are dupes / money created from nothing):
  - an accepted tx_id appears twice inside one session (with --global-tx-ids: across all sessions);
  - wallet drift: an audit/detach with drift != 0, or a wallet line whose balance != expected;
  - mail_id_collision (same MailId, different content = counter desync);
  - unclassified wallet reason (every AddWheels/TrySpendWheels reason must be in ReasonRules);
  - AUCTION_BUY that does not split exactly: gross == sink + escrow;
  - a failed in-engine dupe test (hoe.Econ.DupeTest).
  Rejected replays (dup_rejected, mail_replay_rejected, mail_claim_rejected, rate_limited) are
  protections that WORKED and are reported, not failed.

Balance verdict (needs >= --min-faucet wheels of faucet volume, otherwise "insufficient data"):
  inflation proxy = (faucet - net sink) / faucet must stay within +-10% (docs/04 §9: +-10% per season),
  i.e. sink/faucet in [0.90, 1.10]. Debug wheels (key C, DupeTest) are excluded.

Exit code: 0 = PASS, 1 = FAIL, 2 = no data.
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import sys
import tempfile

SCHEMA = "hoe-econ-ledger/1"
RATIO_MIN = 0.90
RATIO_MAX = 1.10
MIN_FAUCET = 300
PROTECTION_KINDS = ("dup_rejected", "mail_replay_rejected", "mail_claim_rejected", "rate_limited")
SYNTHETIC_TX_TYPES = ("DUPE_TEST_PROBE",)


def _session_time(path):
    name = os.path.basename(path)
    try:
        return dt.datetime.strptime(name[:15], "%Y%m%d_%H%M%S").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def load_session(path):
    """Return (header, events, bad_lines) for one ledger file."""
    header, events, bad = None, [], 0
    try:
        with open(path, encoding="utf-8-sig") as handle:
            for raw in handle:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    obj = json.loads(raw)
                except ValueError:
                    bad += 1
                    continue
                if obj.get("kind") == "session_start":
                    header = obj
                else:
                    events.append(obj)
    except OSError as exc:
        print("warning: skip %s (%s)" % (path, exc), file=sys.stderr)
        return None, [], 0
    return header, events, bad


def collect(paths, since_minutes=None):
    files = []
    for path in paths:
        if os.path.isdir(path):
            files.extend(sorted(glob.glob(os.path.join(path, "*.jsonl"))))
        elif os.path.isfile(path):
            files.append(path)
    cutoff = None
    if since_minutes:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=since_minutes)
    sessions = []
    for path in files:
        if cutoff is not None:
            started = _session_time(path)
            if started is not None and started < cutoff:
                continue
        header, events, bad = load_session(path)
        if header is None and not events:
            continue
        sessions.append({"path": path, "header": header or {}, "events": events, "bad_lines": bad})
    return sessions


def analyze_session(session):
    header, events = session["header"], session["events"]
    sid = header.get("session") or os.path.basename(session["path"])
    res = {
        "session": sid,
        "path": session["path"],
        "schema_ok": header.get("schema") == SCHEMA,
        "bad_lines": session["bad_lines"],
        "faucet": 0, "sink": 0, "refund": 0, "debug": 0, "baseline": 0,
        "transfer_in": 0, "transfer_out": 0,
        "faucets": collections.Counter(), "sinks": collections.Counter(),
        "tx_count": 0, "tx_types": collections.Counter(),
        "protections": collections.Counter(),
        "violations": [],
        "tx_ids": [],
        "wallets": set(),
        "player_hours": 0.0,
        "duration_sec": 0.0,
        "payout_lost": 0,
        "dupe_tests": {"pass": 0, "fail": 0},
    }
    seen_tx = set()
    first_seen, last_seen, detached = {}, {}, {}
    max_t = 0.0

    for ev in events:
        kind = ev.get("kind")
        t = float(ev.get("t", 0.0) or 0.0)
        max_t = max(max_t, t)
        wallet = ev.get("wallet")
        if wallet:
            res["wallets"].add(wallet)
            first_seen.setdefault(wallet, t)
            last_seen[wallet] = t

        if kind == "wallet":
            flow, delta = ev.get("flow"), int(ev.get("delta", 0))
            source = ev.get("source", "?")
            if flow == "faucet":
                res["faucet"] += delta
                res["faucets"][source] += delta
            elif flow == "sink":
                res["sink"] += -delta
                res["sinks"][source] += -delta
            elif flow == "refund":
                res["refund"] += delta
            elif flow == "debug":
                res["debug"] += delta
            elif flow == "transfer":
                if delta > 0:
                    res["transfer_in"] += delta
                else:
                    res["transfer_out"] += -delta
            else:
                res["violations"].append("unclassified reason '%s' (%+d) for %s" % (ev.get("reason"), delta, wallet))
            if "expected" in ev and "balance" in ev and int(ev["expected"]) != int(ev["balance"]):
                res["violations"].append("wallet drift at entry %s: %s balance %s != expected %s"
                                         % (ev.get("entry"), wallet, ev["balance"], ev["expected"]))
        elif kind == "baseline":
            res["baseline"] += int(ev.get("delta", 0))
        elif kind == "tx":
            tx_id, ttype = ev.get("tx_id"), ev.get("type", "?")
            res["tx_count"] += 1
            res["tx_types"][ttype] += 1
            if tx_id in seen_tx:
                res["violations"].append("duplicate accepted tx_id %s (%s)" % (tx_id, ttype))
            seen_tx.add(tx_id)
            if ttype not in SYNTHETIC_TX_TYPES:
                res["tx_ids"].append(tx_id)
            faucet, sink = int(ev.get("faucet", 0)), int(ev.get("sink", 0))
            res["debug"] += int(ev.get("debug", 0))
            if faucet:
                res["faucet"] += faucet
                res["faucets"]["tx:" + ttype.lower()] += faucet
            if sink:
                res["sink"] += sink
                res["sinks"]["tx:" + ttype.lower()] += sink
            if ttype == "AUCTION_BUY":
                gross, escrow = int(ev.get("gross", 0)), int(ev.get("escrow", 0))
                if gross != sink + escrow:
                    res["violations"].append("AUCTION_BUY tx %s does not split: gross %d != sink %d + escrow %d"
                                             % (tx_id, gross, sink, escrow))
                if ev.get("note") == "payout_lost_seller_offline":
                    res["payout_lost"] += 1
        elif kind in PROTECTION_KINDS:
            res["protections"][kind] += 1
        elif kind == "mail_id_collision":
            res["violations"].append("mail_id_collision MailId %s (%s)" % (ev.get("mail_id"), wallet))
        elif kind == "audit":
            if int(ev.get("drift_count", 0)) != 0:
                res["violations"].append("audit '%s': %s wallet(s) drifted" % (ev.get("reason"), ev.get("drift_count")))
        elif kind == "detach":
            detached[wallet] = t
            if int(ev.get("drift", 0)) != 0:
                res["violations"].append("detach drift %s for %s" % (ev.get("drift"), wallet))
        elif kind == "dupe_test":
            if ev.get("pass"):
                res["dupe_tests"]["pass"] += 1
            else:
                failed = [c.get("name") for c in ev.get("checks", []) if not c.get("pass")]
                res["dupe_tests"]["fail"] += 1
                res["violations"].append("dupe test FAILED: %s" % ", ".join(failed or ["?"]))
        elif kind == "session_end":
            max_t = max(max_t, float(ev.get("duration_sec", 0.0) or 0.0))

    res["duration_sec"] = max_t
    for wallet, start in first_seen.items():
        end = detached.get(wallet, max_t)
        res["player_hours"] += max(0.0, end - start) / 3600.0
    if not res["schema_ok"]:
        res["violations"].append("missing/unknown schema (expected %s)" % SCHEMA)
    return res


def summarize(sessions, global_tx_ids=False, min_faucet=MIN_FAUCET):
    per = [analyze_session(s) for s in sessions]
    total = {
        "sessions": len(per), "faucet": 0, "sink": 0, "refund": 0, "debug": 0,
        "tx_count": 0, "player_hours": 0.0, "payout_lost": 0,
        "faucets": collections.Counter(), "sinks": collections.Counter(),
        "protections": collections.Counter(), "dupe_tests": {"pass": 0, "fail": 0},
    }
    violations, warnings = [], []
    tx_owner = {}
    for res in per:
        for key in ("faucet", "sink", "refund", "debug", "tx_count", "player_hours", "payout_lost"):
            total[key] += res[key]
        total["faucets"].update(res["faucets"])
        total["sinks"].update(res["sinks"])
        total["protections"].update(res["protections"])
        for key in ("pass", "fail"):
            total["dupe_tests"][key] += res["dupe_tests"][key]
        violations.extend("%s: %s" % (res["session"], v) for v in res["violations"])
        for tx_id in res["tx_ids"]:
            if tx_id in tx_owner and tx_owner[tx_id] != res["session"]:
                msg = "tx_id %s reused across sessions %s and %s (counter rollback?)" % (tx_id, tx_owner[tx_id], res["session"])
                (violations if global_tx_ids else warnings).append(msg)
            tx_owner.setdefault(tx_id, res["session"])
        if res["payout_lost"]:
            warnings.append("%s: %d auction payout(s) burned - seller was offline" % (res["session"], res["payout_lost"]))

    net_sink = total["sink"] - total["refund"]
    ratio = (float(net_sink) / total["faucet"]) if total["faucet"] > 0 else None
    inflation = (float(total["faucet"] - net_sink) / total["faucet"]) if total["faucet"] > 0 else None
    if total["faucet"] < min_faucet:
        balance = "INSUFFICIENT_DATA"
    else:
        balance = "PASS" if RATIO_MIN <= ratio <= RATIO_MAX else "FAIL"
    ph = total["player_hours"]
    summary = {
        "schema": "hoe-econ-ledger-summary/1",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sessions": total["sessions"],
        "tx_count": total["tx_count"],
        "player_hours": round(ph, 3),
        "faucet_total": total["faucet"],
        "sink_total": total["sink"],
        "refund_total": total["refund"],
        "debug_total": total["debug"],
        "sink_to_faucet_ratio": None if ratio is None else round(ratio, 3),
        "inflation_proxy_pct": None if inflation is None else round(inflation * 100.0, 1),
        "faucet_per_player_hour": round(total["faucet"] / ph, 1) if ph > 0 else None,
        "sink_per_player_hour": round(net_sink / ph, 1) if ph > 0 else None,
        "faucets": dict(total["faucets"].most_common()),
        "sinks": dict(total["sinks"].most_common()),
        "protections": dict(total["protections"]),
        "dupe_tests": total["dupe_tests"],
        "integrity": "PASS" if not violations else "FAIL",
        "balance": balance,
        "violations": violations,
        "warnings": warnings,
        "per_session": [
            {"session": r["session"], "duration_sec": round(r["duration_sec"], 1), "wallets": len(r["wallets"]),
             "tx_count": r["tx_count"], "faucet": r["faucet"], "sink": r["sink"] - r["refund"],
             "violations": len(r["violations"])}
            for r in per
        ],
    }
    return summary


def verdict(summary, integrity_only=False):
    if summary["sessions"] == 0:
        return "NO DATA", 2
    if summary["integrity"] != "PASS":
        return "FAIL", 1
    if not integrity_only and summary["balance"] == "FAIL":
        return "FAIL", 1
    return "PASS", 0


def print_summary(summary, integrity_only=False):
    print("HOE economy ledger summary (%s)" % summary["generated_utc"])
    print("  sessions %d, tx %d, player-hours %.2f" % (summary["sessions"], summary["tx_count"], summary["player_hours"]))
    print("  faucet %d, sink %d (refunds %d), debug %d (excluded)"
          % (summary["faucet_total"], summary["sink_total"], summary["refund_total"], summary["debug_total"]))
    if summary["sink_to_faucet_ratio"] is not None:
        print("  sink/faucet %.3f, inflation proxy %+.1f%% (target +-10%%)"
              % (summary["sink_to_faucet_ratio"], summary["inflation_proxy_pct"]))
    if summary["faucet_per_player_hour"] is not None:
        print("  per player-hour: faucet %.1f, net sink %.1f" % (summary["faucet_per_player_hour"], summary["sink_per_player_hour"]))
    if summary["faucets"]:
        print("  faucets: " + ", ".join("%s=%d" % kv for kv in summary["faucets"].items()))
    if summary["sinks"]:
        print("  sinks:   " + ", ".join("%s=%d" % kv for kv in summary["sinks"].items()))
    prot = summary["protections"]
    print("  protections fired: " + (", ".join("%s=%d" % kv for kv in sorted(prot.items())) if prot else "none"))
    dt_ = summary["dupe_tests"]
    print("  in-engine dupe tests: %d pass, %d fail" % (dt_["pass"], dt_["fail"]))
    for w in summary["warnings"]:
        print("  WARN " + w)
    for v in summary["violations"]:
        print("  VIOLATION " + v)
    print("  integrity: %s, balance: %s%s" % (summary["integrity"], summary["balance"],
                                             " (ignored: --integrity-only)" if integrity_only else ""))
    word, _ = verdict(summary, integrity_only)
    print("VERDICT: %s" % word)


# ---------------------------------------------------------------------------- self-test

class _LedgerWriter(object):
    def __init__(self, path, session):
        self.path, self.session, self.entry = path, session, 0
        self.lines = [{"kind": "session_start", "entry": 0, "schema": SCHEMA, "session": session,
                       "started_utc": "2026-12-05T10:00:00Z", "region": "AshPine"}]

    def add(self, kind, t, **fields):
        self.entry += 1
        line = {"kind": kind, "entry": self.entry, "session": self.session, "t": t}
        line.update(fields)
        self.lines.append(line)

    def wallet(self, t, who, delta, reason, flow, source, balance, expected=None):
        self.add("wallet", t, wallet=who, delta=delta, reason=reason, flow=flow, source=source,
                 balance=balance, expected=balance if expected is None else expected)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as handle:
            for line in self.lines:
                handle.write(json.dumps(line, ensure_ascii=False) + "\n")


def _clean_session(root, name, tx_base=1000, faucet=400, sink=380):
    w = _LedgerWriter(os.path.join(root, name + ".jsonl"), name)
    w.add("baseline", 0.0, wallet="A", reason="start", flow="baseline", wheels=40, mail_wheels=0, delta=40)
    w.wallet(60.0, "A", faucet, "Contract", "faucet", "contract_payout", 40 + faucet)
    w.wallet(120.0, "A", -20, "Buy", "transfer", "auction_buy", 20 + faucet)
    w.add("tx", 120.0, tx_id=tx_base + 1, type="AUCTION_BUY", actor="A", counterparty="Station", gross=20,
          faucet=0, sink=20, debug=0, escrow=0, note="station_supply")
    w.wallet(1800.0, "A", -(sink - 20), "Fee", "sink", "guild_found_fee", 40 + faucet - sink)
    w.add("tx", 1800.0, tx_id=tx_base + 2, type="GUILD_FOUND", actor="A", gross=sink - 20, faucet=0, sink=0, debug=0, escrow=0)
    w.add("rate_limited", 1801.0, wallet="A", op="MAIL_CLAIM", since_last_ms=5)
    w.add("audit", 3600.0, reason="session_end", wallets=1, drift_count=0, drifts=[])
    w.add("dupe_test", 3600.0, wallet="A", **{"pass": True}, failed=0, checks=[])
    w.add("session_end", 3600.0, duration_sec=3600.0, tx_count=2, last_audit_drift=0)
    return w


def self_test():
    failures = []

    def case(name, cond):
        print("  [%s] %s" % ("ok" if cond else "FAIL", name))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as root:
        # 1. Clean balanced session -> PASS (ratio 0.95).
        d1 = os.path.join(root, "clean")
        os.makedirs(d1)
        _clean_session(d1, "20261205_100000_aaaa0001").save()
        s = summarize(collect([d1]))
        case("clean session integrity PASS", s["integrity"] == "PASS")
        case("clean session ratio 0.95 -> balance PASS", s["balance"] == "PASS" and abs(s["sink_to_faucet_ratio"] - 0.95) < 1e-6)
        case("protection counted, not failed", s["protections"].get("rate_limited") == 1)
        case("verdict PASS exit 0", verdict(s) == ("PASS", 0))
        case("player-hours ~1.0", abs(s["player_hours"] - 1.0) < 1e-6)

        # 2. Duplicate accepted tx id inside a session -> FAIL.
        d2 = os.path.join(root, "dupe")
        os.makedirs(d2)
        w = _clean_session(d2, "20261205_110000_aaaa0002")
        w.add("tx", 1900.0, tx_id=1001, type="AUCTION_RECLAIM", actor="A", gross=0, faucet=0, sink=0, debug=0, escrow=0)
        w.save()
        s = summarize(collect([d2]))
        case("duplicate tx_id -> integrity FAIL", s["integrity"] == "FAIL" and verdict(s)[1] == 1)

        # 3. Wallet drift (balance != expected) and failed audit -> FAIL.
        d3 = os.path.join(root, "drift")
        os.makedirs(d3)
        w = _clean_session(d3, "20261205_120000_aaaa0003")
        w.wallet(2000.0, "A", 5, "Contract", "faucet", "contract_payout", 999, expected=65)
        w.add("audit", 2001.0, reason="console", wallets=1, drift_count=1, drifts=[])
        w.save()
        s = summarize(collect([d3]))
        case("wallet drift -> FAIL", s["integrity"] == "FAIL" and len(s["violations"]) >= 2)

        # 4. Unclassified reason, mail collision, bad auction split, failed dupe test -> FAIL (4 violations).
        d4 = os.path.join(root, "misc")
        os.makedirs(d4)
        w = _clean_session(d4, "20261205_130000_aaaa0004")
        w.wallet(2100.0, "A", 7, "SomethingNew", "unclassified", "unclassified", 67)
        w.add("mail_id_collision", 2101.0, wallet="A", mail_id=5)
        w.add("tx", 2102.0, tx_id=1010, type="AUCTION_BUY", actor="A", counterparty="B", gross=30, faucet=0, sink=3,
              debug=0, escrow=20, mail_id=6)
        w.add("dupe_test", 2103.0, wallet="A", **{"pass": False}, failed=1, checks=[{"name": "tx_replay_rejected", "pass": False}])
        w.save()
        s = summarize(collect([d4]))
        case("unclassified/collision/split/dupe-test -> 4 violations", s["integrity"] == "FAIL" and len(s["violations"]) == 4)

        # 5. Inflationary but clean -> balance FAIL, integrity-only PASS.
        d5 = os.path.join(root, "inflation")
        os.makedirs(d5)
        _clean_session(d5, "20261205_140000_aaaa0005", faucet=1000, sink=200).save()
        s = summarize(collect([d5]))
        case("inflation 80% -> balance FAIL", s["balance"] == "FAIL" and verdict(s)[1] == 1)
        case("--integrity-only -> PASS", verdict(s, integrity_only=True) == ("PASS", 0))

        # 6. Small faucet -> insufficient data (not a failure).
        d6 = os.path.join(root, "small")
        os.makedirs(d6)
        _clean_session(d6, "20261205_150000_aaaa0006", faucet=100, sink=60).save()
        s = summarize(collect([d6]))
        case("faucet < min -> INSUFFICIENT_DATA, PASS", s["balance"] == "INSUFFICIENT_DATA" and verdict(s)[1] == 0)

        # 7. tx_id reuse across sessions: warning by default, FAIL with --global-tx-ids.
        d7 = os.path.join(root, "rollback")
        os.makedirs(d7)
        _clean_session(d7, "20261205_160000_aaaa0007").save()
        _clean_session(d7, "20261205_170000_aaaa0008").save()
        s = summarize(collect([d7]))
        case("cross-session reuse -> warning only", s["integrity"] == "PASS" and len(s["warnings"]) == 2)
        s = summarize(collect([d7]), global_tx_ids=True)
        case("cross-session reuse + --global-tx-ids -> FAIL", s["integrity"] == "FAIL")

        # 8. No data.
        d8 = os.path.join(root, "empty")
        os.makedirs(d8)
        case("empty dir -> NO DATA exit 2", verdict(summarize(collect([d8])))[1] == 2)

    print("self-test: %s" % ("PASS" if not failures else "FAIL (%s)" % ", ".join(failures)))
    return 0 if not failures else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="EconomyLedger dirs or .jsonl files")
    parser.add_argument("--since-minutes", type=float, default=None, help="only sessions started in the last N minutes")
    parser.add_argument("--json", dest="json_out", default=None, help="write the summary as JSON")
    parser.add_argument("--global-tx-ids", action="store_true",
                        help="tx ids must be unique across ALL sessions (one persistent region)")
    parser.add_argument("--integrity-only", action="store_true", help="ignore the balance verdict")
    parser.add_argument("--min-faucet", type=int, default=MIN_FAUCET, help="faucet volume needed for a balance verdict")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.paths:
        parser.error("give at least one EconomyLedger dir or .jsonl file (or --self-test)")

    summary = summarize(collect(args.paths, args.since_minutes), args.global_tx_ids, args.min_faucet)
    print_summary(summary, args.integrity_only)
    word, code = verdict(summary, args.integrity_only)
    summary["verdict"] = word
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, ensure_ascii=False, indent=2)
        print("summary written: %s" % args.json_out)
    return code


if __name__ == "__main__":
    sys.exit(main())
