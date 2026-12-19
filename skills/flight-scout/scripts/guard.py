#!/usr/bin/env python3
"""Query guard: fingerprint dedup, TTL cache, per-source budget (fails closed).
Usage:
  guard.py check --source S --stage scan|verify --fp-json '{...}'
  guard.py store --source S --stage scan|verify --fp-json '{...}' --result-file F
  guard.py reset
check prints JSON {"action": "cache_hit|go|budget_exceeded"}; exit code 3 when budget exceeded.
"""
import argparse, hashlib, json, sys, time
from pathlib import Path

D = Path(".flight_scout")
D.mkdir(exist_ok=True)
CACHE, BUDGET = D / "cache.json", D / "budget.json"
TTL = 24 * 3600
LIMITS = {"scan": 2, "verify": 8}


def load(p):
    return json.loads(p.read_text()) if p.exists() else {}


def fingerprint(raw):
    d = json.loads(raw)
    key = json.dumps({k: d[k] for k in sorted(d)}, sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest(), d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "store", "reset"])
    ap.add_argument("--source")
    ap.add_argument("--stage", choices=LIMITS)
    ap.add_argument("--fp-json")
    ap.add_argument("--result-file")
    a = ap.parse_args()
    if a.cmd == "reset":
        BUDGET.write_text("{}")
        print("{}")
        return
    h, d = fingerprint(a.fp_json)
    cache, bud = load(CACHE), load(BUDGET)
    if a.cmd == "check":
        e = cache.get(h)
        if e and time.time() - e["ts"] < TTL:
            print(json.dumps({"action": "cache_hit", "fingerprint": h, "ts": e["ts"], "result": e["result"]}))
            return
        bk = f"{a.source}|{a.stage}"
        if a.stage == "scan":
            bk += f"|{d.get('origin')}-{d.get('dest')}"
        if bud.get(bk, 0) >= LIMITS[a.stage]:
            print(json.dumps({"action": "budget_exceeded", "bucket": bk}))
            sys.exit(3)
        bud[bk] = bud.get(bk, 0) + 1
        BUDGET.write_text(json.dumps(bud))
        print(json.dumps({"action": "go", "fingerprint": h, "used": bud[bk], "limit": LIMITS[a.stage]}))
    else:
        cache[h] = {"ts": time.time(), "source": a.source, "result": json.load(open(a.result_file))}
        CACHE.write_text(json.dumps(cache))
        print(json.dumps({"stored": h}))


main()
