---
name: flight-scout
description: Scout date and nearby-airport combinations across a 1-2 month travel window to find the cheapest flight options, then assist booking via deep links or Playwright with a visible sidecar browser. Asks the user for month, origin, destination, passenger composition (adults/children/infants), and trip type; returns a single merged ranked table (cheapest-first) with rich-HTML flight details and sources per row. Uses minimal, cached searches and tracker-less browsing to avoid repeated-lookup effects and stale data. Needs a persistent filesystem for its cache.
runs_on: agent_runtimes with persistent filesystem (laptop, Perplexity Computer, Claude remote runs)
---

# flight-scout

Find the cheapest flight combinations in a 1-month (one-way) or 2-month (round-trip) window, covering nearby airports by default, ranked by aggregated total price, with per-row source audit. Optional second phase: assisted booking.

## Step 0: environment check (mandatory, before anything else)

Run `python scripts/env_check.py` (add `--expect-prior` on every turn after the first).
- persistent = true: multi-turn mode; the cache and budgets work across turns.
- persistent = false or "unknown": show the returned warning to the user verbatim. Tell them the cache only works on a persistent filesystem (their laptop, or a persistent sandbox such as Perplexity Computer or Claude remote runs), and that a short-lived sandbox or plain browser chat will lose it between turns. Then switch to single-turn mode: gather all inputs, run the whole funnel in ONE turn, and at the end print `python scripts/guard.py export` output in a code block so the user can paste it back next time (restore with `guard.py import --file`).
- A sentinel from an earlier turn that has gone missing proves the filesystem was reset; first-turn detection is only heuristic, so always show the warning when the result is not a clean true.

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
- Search space = origins x destinations x dates x pax composition. Pruning is REQUIRED before deep verification. Different airport pairs are different routes.

## Search strategy (minimal-touch funnel)

The same route must not be looked up repeatedly from the same IP. The budgets below are enforced by scripts/guard.py and fail closed.

Pass 1, calendar scan (1 call per source per airport pair):
- Google Flights calendar/price graph (two months per page, no public API, scrape carefully), Skyscanner cheapest-month with nearby airports, Kayak/Momondo flexible dates. Direct APIs (Amadeus, Skyscanner partner) only if credentials exist.
- Rank ALL airport pairs by cheapest window-level fare; prune to the top 5 airport pairs (configurable 3-5; tune after real runs) and pick the top 3 date pairs overall.

Pass 2, deep verify (max 3 calls per source per run, one per top date pair):
- Live bookable fares only for those top 3 date pairs.
- Any one source + airport pair gets at most 3 touches per run, scan and verify combined.
- Include India OTAs for India origins (MakeMyTrip, Cleartrip, Yatra, EaseMyTrip, airline-direct). Spread verification across different sources instead of hammering one.
- Single parallel batch; never loop back to search mid-run. After a run, repeat touches are blocked for 24h by the cache; use price alerts for later monitoring.

## Browsing hygiene (tracker-less, one session per source)

Published tests find no consistent price effect from incognito or repeated searches, but the user reports inflated fares on repeated same-route lookups from one IP, so treat each lookup as costly. Layer these, since browser and network defences solve different problems:

- Browser: Mullvad Browser (uniform fingerprint, strongest without Tor) or Brave private window (fingerprint randomization, built-in tracker blocking) are preferred. Alternatives: LibreWolf (hardened Firefox), Tor Browser (strongest anonymity but slow and often blocked by OTAs), Safari Private + iCloud Private Relay (requires iCloud+).
- Network: Mullvad Browser and LibreWolf do not hide the IP, so pair them with a VPN or per-session exit IP. Regional exits can change displayed fares, but currency conversion and foreign-transaction fees can erase any saving; compare only per request and mind site ToS.
- State: a fresh profile or container per source; never reuse cookies or sessions between OTAs.
- Behaviour: one lookup per source, then alerts.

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
- Below the table: cheapest callout, fastest callout (each with airport pair), excluded-source notes, data timestamp, and the persistence warning if one applied.

## Scripts

Run from the working directory; state is stored in .flight_scout/.

- scripts/env_check.py [--expect-prior]: Step 0 persistence detection.
- scripts/guard.py reset: start of every run; clears budget counters.
- scripts/guard.py check --source S --stage scan|verify --fp-json '{...}': BEFORE each search. Returns cache_hit (use the cached result, do not search), go (proceed), or exits 3 with budget_exceeded (do NOT search, do NOT retry; note the skipped source).
- scripts/guard.py store --source S --stage scan|verify --fp-json '{...}' --result-file F: AFTER each search, to cache the result for 24h.
- scripts/guard.py export / import --file F: move the cache between environments or turns when the filesystem is not persistent.
- scripts/rank.py in.json --adults A --children C --infants I [--text]: merges duplicate itineraries across sources, aggregates party fares, sorts by total then duration, prints the table (use --text for ' / ' leg separator).

The fingerprint JSON must include origin, dest, dates, pax counts and cabin so identical searches hash identically.

## Phase 2: booking handoff (only after the user picks a row)

1. Prefer deep links with pre-filled params.
2. Playwright fallback only when no deep link exists; keep the browser open and visible (human-in-the-loop), narrating each step.
3. Re-verify the live fare on the booking page; if it differs from the table, warn with the delta BEFORE proceeding. This is the one allowed extra touch.
4. HARD STOP at payment and PII: never enter payment details or passport information, never click final purchase.

## NFRs

1. Query budgets (fail closed): 1 scan per source per airport pair, 3 verifies per source per run, 3 touches per source per airport pair.
2. Fingerprint dedup: identical fingerprints are cache-served, never re-issued.
3. TTL cache: 24h default; surface the data timestamp. Effective only on a persistent filesystem (see Step 0).
4. Single-pass batching: deep-verify calls in parallel, once. No conversational re-searching.
5. Graceful degradation: blocked or rate-limited sources are noted and skipped, never retry-looped.
6. Tracker-less, one-session-per-source browsing as described above.
7. Access realism: Google Flights has no public API; scraping needs throttling. Declare coverage honestly.
8. Fair use: respect rate limits and ToS.
9. Booking safety: re-verify fare pre-handoff; never submit payment or PII autonomously.
