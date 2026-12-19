#!/usr/bin/env python3
"""Aggregate party fares, merge duplicate itineraries across sources, rank, render table.
Input JSON list of itineraries:
 {"route": "BLR-SHJ", "source": "Google Flights", "currency": "INR", "stops": 0,
  "legs": [{"flight": "AI 983", "from": "BLR", "to": "SHJ", "dep": "02:15 IST", "arr": "05:10 GST",
            "date": "2027-03-12", "minutes": 275}],
  "fare": {"adult": 10000, "child": 9000, "infant": 1500}}   # per pax, both legs combined
Usage: rank.py in.json --adults 2 --children 1 --infants 1 [--text]
Sort: total ascending, ties by total minutes ascending.
"""
import argparse, json
from collections import OrderedDict


def total(f, A, C, I):
    return f["adult"] * A + f.get("child", f["adult"]) * C + f.get("infant", 0) * I


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("infile")
    ap.add_argument("--adults", type=int, required=True)
    ap.add_argument("--children", type=int, default=0)
    ap.add_argument("--infants", type=int, default=0)
    ap.add_argument("--text", action="store_true", help="use ' / ' instead of <br> between legs")
    a = ap.parse_args()
    rows = OrderedDict()
    for it in json.load(open(a.infile)):
        k = (it["route"], tuple((l["flight"], l["date"], l["dep"]) for l in it["legs"]))
        t = total(it["fare"], a.adults, a.children, a.infants)
        r = rows.setdefault(k, {**it, "total": t, "sources": set()})
        r["sources"].add(it["source"])
        if t < r["total"]:
            r["total"], r["fare"] = t, it["fare"]
    pax = a.adults + a.children + a.infants
    sep = " / " if a.text else "<br>"
    mins = lambda r: sum(l["minutes"] for l in r["legs"])
    out = sorted(rows.values(), key=lambda r: (r["total"], mins(r)))
    print("| # | Route | Flights | Dates | Duration | Stops | Total (all pax) | Per-pax | Sources |")
    print("|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(out, 1):
        legs = sep.join(f"{l['flight']} · {l['from']}→{l['to']} · dep {l['dep']} → arr {l['arr']}" for l in r["legs"])
        m = mins(r)
        dates = " – ".join(dict.fromkeys(l["date"] for l in r["legs"]))
        cur = r.get("currency", "INR")
        print(f"| {i} | {r['route']} | {legs} | {dates} | {m // 60}h {m % 60:02d}m | {r['stops']} | {cur} {r['total']:,} | {cur} {r['total'] // pax:,} | {', '.join(sorted(r['sources']))} |")
    if out:
        f = min(out, key=mins)
        print(f"\nCheapest: #1 {out[0]['route']} | Fastest: #{out.index(f) + 1} {f['route']}")


main()
