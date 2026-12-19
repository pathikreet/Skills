#!/usr/bin/env python3
"""Query guard: fingerprint dedup, TTL cache, per-source budgets (fails closed).
Usage:
  guard.py reset
  guard.py check  --source S --stage scan|verify --fp-json '{...}'
  guard.py store  --source S --stage scan|verify --fp-json '{...}' --result-file F
  guard.py export            (prints unexpired cache as JSON, for single-turn / ephemeral mode)
  guard.py import --file F   (merges a previously exported cache)
check prints JSON {"action": "cache_hit|go|budget_exceeded"}; exit code 3 when budget exceeded.
Budgets (per run, reset by `reset`): scan 1 per source per airport pair; verify 3 per source
(top 3 date pairs overall); any source+airport pair at most 3 touches (scan + verify combined).
The fingerprint JSON must include origin, dest, dates, pax counts and cabin.
"""
import argparse, hashlib, json, sys, time
from pathlib import Path

D = Path(".flight_scout")
D.mkdir(exist_ok=True)
CACHE, BUDGET = D / "cache.json", D / "budget.json"
TTL = 24 * 3600
SCAN_PER_PAIR = 1
VERIFY_PER_SOURCE = 3
TOUCHES_PER_PAIR = 3


def load(p):
    return json.loads(p.read_text()) if p.exists() else {}


def fingerprint(raw):
    d = json.loads(raw)
    key = json.dumps({k: d[k] for k in sorted(d)}, sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest(), d


def over_budget(bud, source, stage, pair):
    if stage == "scan" and bud.get(f"{source}|scan|{pair}", 0) >= SCAN_PER_PAIR:
        return f"{source}|scan|{pair}"
    if stage == "verify" and bud.get(f"{source}|verify", 0) >= VERIFY_PER_SOURCE:
        return f"{source}|verify"
    if bud.get(f"{source}|touch|{pair}", 0) >= TOUCHES_PER_PAIR:
        return f"{source}|touch|{pair}"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "store", "reset", "export", "import"])
    ap.add_argument("--source")
    ap.add_argument("--stage", choices=["scan", "verify"])
    ap.add_argument("--fp-json")
    ap.add_argument("--result-file")
    ap.add_argument("--file")
    a = ap.parse_args()
    cache, bud = load(CACHE), load(BUDGET)
    now = time.time()
    if a.cmd == "reset":
        BUDGET.write_text("{}")
        print("{}")
        return
    if a.cmd == "export":
        print(json.dumps({k: v for k, v in cache.items() if now - v["ts"] < TTL}))
        return
    if a.cmd == "import":
        inc = json.load(open(a.file))
        for k, v in inc.items():
            if now - v["ts"] < TTL and k not in cache:
                cache[k] = v
        CACHE.write_text(json.dumps(cache))
        print(json.dumps({"imported": len(inc)}))
        return
    h, d = fingerprint(a.fp_json)
    pair = f"{d.get('origin')}-{d.get('dest')}"
    if a.cmd == "check":
        e = cache.get(h)
        if e and now - e["ts"] < TTL:
            print(json.dumps({"action": "cache_hit", "fingerprint": h, "ts": e["ts"], "result": e["result"]}))
            return
        blocked = over_budget(bud, a.source, a.stage, pair)
        if blocked:
            print(json.dumps({"action": "budget_exceeded", "bucket": blocked}))
            sys.exit(3)
        for k in (f"{a.source}|{a.stage}|{pair}" if a.stage == "scan" else f"{a.source}|verify", f"{a.source}|touch|{pair}"):
            bud[k] = bud.get(k, 0) + 1
        BUDGET.write_text(json.dumps(bud))
        print(json.dumps({"action": "go", "fingerprint": h, "budget": bud}))
    else:
        cache[h] = {"ts": now, "source": a.source, "result": json.load(open(a.result_file))}
        CACHE.write_text(json.dumps(cache))
        print(json.dumps({"stored": h}))


main()
