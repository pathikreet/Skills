---
name: flight-scout
description: Scout date and nearby-airport combinations across a 1-2 month travel window to find the cheapest flight options, priced as sold in the country the user is running the skill from. Asks the user for month, origin, destination, passenger composition (adults/children/infants), and trip type; returns a single merged ranked table (cheapest-first) with rich-HTML flight details and sources per row. Uses minimal, cached searches and tracker-less browsing (Brave private window first, Brave private window with Tor only as a fallback), then optionally assists booking via deep links or Playwright with a visible sidecar browser. Needs a persistent filesystem for its cache.
runs_on: agent_runtimes with persistent filesystem (laptop, Perplexity Computer, Claude remote runs)
---

# flight-scout

Find the cheapest flight combinations in a 1-month (one-way) or 2-month (round-trip) window, covering nearby airports by default, ranked by aggregated total price, with per-row source audit. All prices are as sold in the user's current country. Optional second phase: assisted booking.

## Step 0: environment and country check (mandatory, before anything else)

1. Run `python scripts/env_check.py` (add `--expect-prior` on every turn after the first).
- persistent = true: multi-turn mode; the cache and budgets work across turns.
- persistent = false or "unknown": show the returned warning to the user verbatim. Tell them the cache only works on a persistent filesystem (their laptop, or a persistent sandbox such as Perplexity Computer or Claude remote runs), and that a short-lived sandbox or plain browser chat will lose it between turns. Then switch to single-turn mode: gather all inputs, run the whole funnel in ONE turn, and at the end print `python scripts/guard.py export` output in a code block so the user can paste it back next time (restore with `guard.py import --file`).
- A sentinel from an earlier turn that has gone missing proves the filesystem was reset; first-turn detection is only heuristic, so always show the warning when the result is not a clean true.

2. Run `python scripts/locale_check.py` (see Point of sale). Then run `python scripts/browser_pick.py` to choose the browser (see Browsing hygiene).

## Point of sale: prices for the user's current country

Airlines and OTAs set many fares by country of purchase, so the user must see fares as sold in the country they are running the skill from.

- `scripts/locale_check.py` detects the country from the machine's IP and returns the currency plus ready-made settings: Google Flights `gl`/`hl`/`curr`, Skyscanner `market`/`locale`/`currency`, and the matching Kayak domain. Apply them to every source (for example Google Flights URL parameters `gl=in&hl=en&curr=INR`; use country-local OTAs such as MakeMyTrip for India).
- If `ask_user` is true (no network, unknown country, or the detected country differs from the one the user states), ask the user which country they are in and re-run with `--country CC`. Hosted agent sandboxes usually sit in another country, so their IP country is NOT the user's country; say so and warn that prices would reflect the wrong market unless the skill runs on the user's own machine or network.
- Any VPN must exit in the user's home country. Re-run `locale_check.py` after connecting; the detected country must equal the home country.
- Tor exits are in random countries. Use the Tor window only as a fallback (see Browsing hygiene) and treat its fares as unverified for the user's country.
- After each page loads, confirm the displayed currency equals the expected currency; if not, discard that fare.
- State the country and currency at the top of the results, for example "Prices in INR as sold in India".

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

The same route must not be looked up repeatedly from the same IP. The budgets below are enforced by scripts/guard.py and fail closed. Because the user's own IP is used first, these budgets are the main protection.

Pass 1, calendar scan (1 call per source per airport pair):
- Google Flights calendar/price graph (two months per page, no public API, scrape carefully), Skyscanner cheapest-month with nearby airports, Kayak/Momondo flexible dates. Direct APIs (Amadeus, Skyscanner partner) only if credentials exist.
- Rank ALL airport pairs by cheapest window-level fare; prune to the top 5 airport pairs (configurable 3-5; tune after real runs) and pick the top 3 date pairs overall.

Pass 2, deep verify (max 3 calls per source per run, one per top date pair):
- Live bookable fares only for those top 3 date pairs.
- Any one source + airport pair gets at most 3 touches per run, scan and verify combined.
- Include country-local OTAs (for India: MakeMyTrip, Cleartrip, Yatra, EaseMyTrip, airline-direct). Spread verification across different sources instead of hammering one.
- Single parallel batch; never loop back to search mid-run. After a run, repeat touches are blocked for 24h by the cache; use price alerts for later monitoring.

## Browsing hygiene (tracker-less, one session per source)

Published tests find no consistent price effect from incognito or repeated searches, but the user reports inflated fares on repeated same-route lookups, so treat each lookup as costly.

Run `python scripts/browser_pick.py` and use the returned `choice`. It returns the first installed option in this order:

1. Brave private window (`brave --incognito`): Shields block third-party trackers and cross-site cookies and randomize the fingerprint; no history or cookies are kept. It uses the user's own IP, so fares match their country.
2. Brave private window with Tor (`brave --incognito --tor`), FALLBACK ONLY: hides the IP, but the exit country is random and it is not Tor Browser (weaker fingerprint protection). Use it for a source only after the plain window was blocked or CAPTCHAed. Accept a fare from it only if the displayed currency equals the user's currency, and label those rows "via Tor, country unverified".
3. Mullvad Browser (uniform fingerprint).
4. LibreWolf (hardened Firefox).
5. Firefox private window with strict Enhanced Tracking Protection and containers.
6. Safari Private Browsing (macOS).
7. Chromium-family incognito: last resort, no tracker blocking.
8. Tor Browser: last fallback, same random-exit-country caveat as option 2.

Pass `--no-tor` to drop the Tor options entirely when the user wants only own-country fares.

Fallback rules:
- If the preferred option is not installed, use the next one and tell the user which and why.
- If a source blocks or CAPTCHAs the session, do not retry it. Re-run `browser_pick.py --skip <ids already tried>` and use the next option for that source only, still honoring the guard.py budgets.
- State: one fresh session per source; never reuse cookies between OTAs.

## Round-trip combination logic

- Price each (outbound, return) pair on the same airport pair two ways: (a) round-trip fare (primary), (b) two one-ways summed (cross-check; mixed carriers can win).
- Each table row = one (outbound, return) combination on one airport pair, both legs in one Flights cell.

## Price aggregation

total = adult_fare x adults + child_fare x children + infant_fee x infants, across BOTH legs. Show total and per-passenger price in the local currency from locale_check.py. Use scripts/rank.py for this.

## Output format

ONE merged table across ALL airport pairs. Sort by Total (all pax) ascending; break ties by total journey Duration ascending (fastest first). For round trips, Duration = onward + return combined.

| # | Route | Flights | Dates | Duration | Stops | Total (all pax) | Per-pax | Sources |
|---|---|---|---|---|---|---|---|---|

Rules:
- Route shows the airport pair (e.g., BLR - SHJ).
- Flights is rich HTML in a single cell: onward leg first, return leg on a NEW LINE via <br>, same cell. Each leg shows airline+flight number, airports, departure and arrival times with timezone and +1d markers. If HTML is not rendered, join legs with " / "; never split legs into separate rows.
- One-way: Flights cell has only the single leg.
- Sources is MANDATORY: every source that verified the fare.
- Above the table: country and currency of sale. Below it: cheapest callout, fastest callout (each with airport pair), excluded-source notes, data timestamp, the browser used, and the persistence warning if one applied.

## Scripts

Run from the working directory; state is stored in .flight_scout/.

- scripts/env_check.py [--expect-prior]: Step 0 persistence detection.
- scripts/locale_check.py [--country CC] [--expect CC]: country, currency and per-source point-of-sale settings.
- scripts/browser_pick.py [--skip IDS] [--no-tor]: detects Brave and the fallback ladder; prints the launch command.
- scripts/guard.py reset: start of every run; clears budget counters.
- scripts/guard.py check --source S --stage scan|verify --fp-json '{...}': BEFORE each search. Returns cache_hit (use the cached result, do not search), go (proceed), or exits 3 with budget_exceeded (do NOT search, do NOT retry; note the skipped source).
- scripts/guard.py store --source S --stage scan|verify --fp-json '{...}' --result-file F: AFTER each search, to cache the result for 24h.
- scripts/guard.py export / import --file F: move the cache between environments or turns when the filesystem is not persistent.
- scripts/rank.py in.json --adults A --children C --infants I [--text]: merges duplicate itineraries across sources, aggregates party fares, sorts by total then duration, prints the table (use --text for ' / ' leg separator).

The fingerprint JSON must include origin, dest, dates, pax counts, cabin and country so identical searches hash identically.

## Phase 2: booking handoff (only after the user picks a row)

1. Prefer deep links with pre-filled params, including the country and currency settings.
2. Playwright fallback only when no deep link exists; keep the browser open and visible (human-in-the-loop), narrating each step.
3. Re-verify the live fare on the booking page; if it differs from the table, warn with the delta BEFORE proceeding. This is the one allowed extra touch.
4. HARD STOP at payment and PII: never enter payment details or passport information, never click final purchase.

## NFRs

1. Query budgets (fail closed): 1 scan per source per airport pair, 3 verifies per source per run, 3 touches per source per airport pair.
2. Fingerprint dedup: identical fingerprints are cache-served, never re-issued.
3. TTL cache: 24h default; surface the data timestamp. Effective only on a persistent filesystem (see Step 0).
4. Single-pass batching: deep-verify calls in parallel, once. No conversational re-searching.
5. Graceful degradation: blocked or rate-limited sources are noted and skipped, never retry-looped.
6. Tracker-less, one-session-per-source browsing via browser_pick.py (Brave private window first, Brave Tor window as fallback).
7. Point of sale: prices always in the user's current country and currency; fares in any other currency or region are discarded, and Tor-sourced fares are labelled unverified.
8. Access realism: Google Flights has no public API; scraping needs throttling. Declare coverage honestly.
9. Fair use: respect rate limits and ToS.
10. Booking safety: re-verify fare pre-handoff; never submit payment or PII autonomously.
