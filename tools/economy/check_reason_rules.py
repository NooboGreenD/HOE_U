#!/usr/bin/env python3
"""Static check: every AddWheels/TrySpendWheels reason in HOE C++ is classified (Sprint 27, docs/16 §3.3).

Parses ReasonRules in HoeEconomyLedgerSubsystem.cpp and every
  X->AddWheels(<n>, TEXT("Reason")) / X->TrySpendWheels(<n>, TEXT("Reason"))
call in HOE/Source. A reason missing from the table would show up as "unclassified" in the
ledger and FAIL the aggregator, so catch it before a playtest.

Usage:
  python3 tools/economy/check_reason_rules.py            # exit 0 = all classified, 1 = gaps
  python3 tools/economy/check_reason_rules.py --list     # print the table
"""
import argparse
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE = os.path.join(ROOT, "HOE", "Source", "HOE")
LEDGER_CPP = os.path.join(SOURCE, "Private", "Economy", "HoeEconomyLedgerSubsystem.cpp")

RULE_RE = re.compile(r'\{\s*TEXT\("((?:[^"\\]|\\.)*)"\)\s*,\s*EHoeWheelFlow::(\w+)\s*,\s*TEXT\("(\w+)"\)\s*\}')
CALL_RE = re.compile(r'\b(AddWheels|TrySpendWheels)\s*\([^;]*?TEXT\("((?:[^"\\]|\\.)*)"\)\s*\)', re.S)


def load_rules(path=LEDGER_CPP):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    return {m.group(1): (m.group(2), m.group(3)) for m in RULE_RE.finditer(text)}


def find_calls(source=SOURCE):
    calls = []
    for dirpath, _, files in os.walk(source):
        for name in files:
            if not name.endswith(".cpp"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            for m in CALL_RE.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                calls.append((m.group(1), m.group(2), os.path.relpath(path, ROOT), line))
    return calls


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="print the classification table")
    args = parser.parse_args(argv)

    rules = load_rules()
    calls = find_calls()
    if args.list:
        for reason, (flow, source) in sorted(rules.items(), key=lambda kv: (kv[1][0], kv[1][1])):
            print("%-12s %-24s %s" % (flow, source, reason))

    gaps, wrong_sign = [], []
    for func, reason, path, line in calls:
        rule = rules.get(reason)
        if rule is None:
            gaps.append((func, reason, path, line))
            continue
        flow = rule[0]
        if func == "AddWheels" and flow == "Sink":
            wrong_sign.append((func, reason, path, line, flow))
        if func == "TrySpendWheels" and flow in ("Faucet", "Refund", "Debug"):
            wrong_sign.append((func, reason, path, line, flow))

    used = {c[1] for c in calls}
    unused = sorted(r for r in rules if r not in used)
    print("reason rules: %d, call sites: %d, distinct reasons: %d" % (len(rules), len(calls), len(used)))
    for func, reason, path, line in gaps:
        print("  UNCLASSIFIED %s(\"%s\") at %s:%d" % (func, reason, path, line))
    for func, reason, path, line, flow in wrong_sign:
        print("  WRONG FLOW   %s(\"%s\") is %s at %s:%d" % (func, reason, flow, path, line))
    for reason in unused:
        print("  note: rule without call site: \"%s\"" % reason)
    ok = not gaps and not wrong_sign
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
