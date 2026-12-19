---
name: flight-scout
description: Scout date and nearby-airport combinations across a 1-2 month travel window to find the cheapest flight options, then assist booking via deep links or Playwright with a visible sidecar browser. Asks the user for month, origin, destination, passenger composition (adults/children/infants), and trip type; returns a single merged ranked table (cheapest-first) with rich-HTML flight details and sources per row. Uses bounded single-pass searches and tracker-minimized browsing hygiene to avoid demand-signal effects and stale data.
runs_on: agent_runtimes
---

# flight-scout

Find the cheapest flight combinations in a 1-month (one-way) or 2-month (round-trip) window, covering nearby airports by default, ranked by aggregated total price, with per-row source audit. Optional second phase: assisted booking.

## Inputs (ask the user before searching, in one consolidated turn)

1. Month: the travel window (e.g., "March 2027").
2. Source airport(s): IATA code(s). Nearby airports included by DEFAULT.
3. Destination airport(s): IATA code(s). Nearby airports included by DEFAULT.
4. Number of adults
5. Number of children (ask ages)
6. Number of infants
7. Trip type: one-way or round trip.
8. Optional (defaults if unstated): cabin class (economy), max layovers (none), budget ceiling (none).

Do not search until 1-7 are confirmed. Nearby-airport inclusion is on unless the user narrows to a single airport.

## Search window

- One-way: 1 calendar month.
- Round trip: 2 calendar months starting from the 1st of the chosen month. Outbound anchored in the chosen month by default; return may fall anywhere in the 2-month window after outbound. The user may relax the anchor if fully date-flexible.
- Return date > outbound date. Rank date PAIRS by calendar-level cost before deep verification.

## Route space

- Enumerate alternate airports for origin and destination; enable "nearby airports" toggles on metasearch sources.
- Search space = origins x destinations x dates x pax composition. Pruning is REQUIRED before deep verification.

## Search strategy (bounded funnel)

Pass 1, cheap scan (2 calls max per source per airport pair):
- Google Flights calendar/price graph (two months per page, no public API, scrape carefully), Skyscanner cheapest-month with nearby airports, Kayak/Momondo flexible dates. Direct APIs (Amadeus, Skyscanner partner) only if credentials exist.
- Rank ALL airport pairs by cheapest window-level fare; prune to the top 5 airport pairs (configurable 3-5; tune after real runs) and their top candidate date pairs.

Pass 2, deep verify (max 8 calls per source per run):
- Live bookable fares only for candidate date pairs on pruned airport pairs.
- Include India OTAs for India origins (MakeMyTrip, Cleartrip, Yatra, EaseMyTrip, airline-direct).
- Single parallel batch; never loop back to search mid-run.

## Round-trip combination logic

- Price each (outbound, return) pair on the same airport pair two ways: (a) round-trip fare (primary), (b) two one-ways summed (cross-check; mixed carriers can win).
- Each table row = one (outbound, return) combination on one airport pair, both legs in one Flights cell.

## Price aggregation

total = adult_fare x adults + child_fare x children + infant_fee x infants, across BOTH legs. Show total and per-passenger price. State currency (default INR for India origins). Use scripts/rank.py for this.

## Output format

ONE merged table across ALL airport pairs. Sort by Total (all pax) ascending; break ties by total journey Duration ascending (fastest first). For round trips, Duration = onward + return combined.

| # | Route | Flights | Dates | Duration | Stops | Total (all pax) | Per-pax | Sources |
|---|---|---|---|---|---|---|---|---|

Rules:
- Route shows the airport pair (e.g., BLR - SHJ).
- Flights is rich HTML in a single cell: onward leg first, return leg on a NEW LINE via <br>, same cell. Each leg shows airline+flight number, airports, departure and arrival times with timezone and +1d markers. If HTML is not rendered, join legs with " / "; never split legs into separate rows.
- One-way: Flights cell has only the single leg.
- Sources is MANDATORY: every source that verified the fare.
- Below the table: cheapest callout, fastest callout (each with airport pair), excluded-source notes, data timestamp.

## Scripts

Always route searches and ranking through these scripts (run from the working directory; state is stored in .flight_scout/).

- scripts/guard.py reset: start of every run; clears budget counters.
- scripts/guard.py check --source S --stage scan|verify --fp-json '{...}': BEFORE each search. Returns cache_hit (use the cached result, do not search), go (proceed), or exits 3 with budget_exceeded (do NOT search, do NOT retry; note the skipped source).
- scripts/guard.py store --source S --stage scan|verify --fp-json '{...}' --result-file F: AFTER each search, to cache the result for 24h.
- scripts/rank.py in.json --adults A --children C --infants I [--text]: merges duplicate itineraries across sources, aggregates party fares, sorts by total then duration, prints the table (use --text for ' / ' leg separator).

The fingerprint JSON must include origin, dest, dates, pax counts and cabin so identical searches hash identically.

## Phase 2: booking handoff (only after the user picks a row)

1. Prefer deep links with pre-filled params.
2. Playwright fallback only when no deep link exists; keep the browser open and visible (human-in-the-loop), narrating each step.
3. Re-verify the live fare on the booking page; if it differs from the table, warn with the delta BEFORE proceeding.
4. HARD STOP at payment and PII: never enter payment details or passport information, never click final purchase.

## NFRs

1. Query budget cap (fails closed): 2 scans per source per airport pair, 8 verifies per source per run.
2. Fingerprint dedup: identical fingerprints are cache-served, never re-issued.
3. TTL cache: 24h default; surface the data timestamp.
4. Single-pass batching: deep-verify calls in parallel, once. No conversational re-searching.
5. Graceful degradation: blocked or rate-limited sources are noted and skipped, never retry-looped.
6. Browsing hygiene: private browsing does NOT lower fares; fares move with inventory, fare buckets and demand. Use it to avoid stale cached fares and reduce tracking. Preference: Brave Private Window, then Safari Private + iCloud Private Relay (requires iCloud+), then Firefox Private with strict ETP and containers.
7. Regional pricing: some OTAs localize price by region/currency; compare only per request, user-gated, mindful of ToS.
8. Access realism: Google Flights has no public API; scraping needs throttling. Declare coverage honestly.
9. Fair use: respect rate limits and ToS.
10. Booking safety: re-verify fare pre-handoff; never submit payment or PII autonomously.
