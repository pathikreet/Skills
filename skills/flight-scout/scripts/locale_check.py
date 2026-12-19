#!/usr/bin/env python3
"""Detect the country the skill is running from and emit point-of-sale settings so fares are shown
as sold in THAT country (airlines and OTAs price by country of purchase).
Usage: locale_check.py [--country IN] [--expect IN]
  --country  user-confirmed country (skips IP lookup)
  --expect   country the user says they are in; a mismatch with the detected IP country is flagged
Output JSON: {"country","currency","google":{"gl","hl","curr"},"skyscanner":{"market","locale","currency"},
              "kayak_domain","ask_user","warning"}
Exit code 0 always; if the country cannot be detected, ask_user is true and the agent MUST ask the user.
Re-run after connecting any VPN: the detected country must still equal the home country.
"""
import argparse, json, urllib.request

# country: (currency, google hl, skyscanner locale, kayak domain)
C = {
    "IN": ("INR", "en", "en-GB", "kayak.co.in"), "US": ("USD", "en", "en-US", "kayak.com"),
    "GB": ("GBP", "en", "en-GB", "kayak.co.uk"), "AE": ("AED", "en", "en-GB", "kayak.ae"),
    "SG": ("SGD", "en", "en-GB", "kayak.sg"), "AU": ("AUD", "en", "en-GB", "kayak.com.au"),
    "CA": ("CAD", "en", "en-CA", "ca.kayak.com"), "DE": ("EUR", "de", "de-DE", "kayak.de"),
    "FR": ("EUR", "fr", "fr-FR", "kayak.fr"), "ES": ("EUR", "es", "es-ES", "kayak.es"),
    "IT": ("EUR", "it", "it-IT", "kayak.it"), "NL": ("EUR", "nl", "nl-NL", "kayak.nl"),
    "JP": ("JPY", "ja", "ja-JP", "kayak.co.jp"), "TH": ("THB", "en", "en-GB", "kayak.co.th"),
    "MY": ("MYR", "en", "en-GB", "kayak.com.my"), "QA": ("QAR", "en", "en-GB", "kayak.qa"),
    "SA": ("SAR", "en", "en-GB", "kayak.sa"), "NZ": ("NZD", "en", "en-GB", "kayak.co.nz"),
    "CH": ("CHF", "en", "en-GB", "kayak.ch"), "ZA": ("ZAR", "en", "en-GB", "kayak.co.za"),
}


def lookup():
    for url, key in (("https://ipapi.co/json/", "country_code"), ("https://ipinfo.io/json", "country")):
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                v = json.load(r).get(key)
                if v:
                    return v.upper()
        except Exception:
            continue
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--country")
    ap.add_argument("--expect")
    a = ap.parse_args()
    cc = (a.country or "").upper() or lookup()
    out = {"country": cc, "ask_user": False, "warning": None}
    if not cc:
        out.update(ask_user=True, warning="Could not detect your country from the IP. Ask the user which country they are in.")
    elif cc not in C:
        out.update(ask_user=True, warning=f"Country {cc} is not in the built-in table. Ask the user for currency and preferred OTA domains.")
    else:
        cur, hl, loc, kayak = C[cc]
        out.update(currency=cur, google={"gl": cc.lower(), "hl": hl, "curr": cur},
                   skyscanner={"market": cc, "locale": loc, "currency": cur}, kayak_domain=kayak)
    if cc and a.expect and a.expect.upper() != cc and not a.country:
        out["warning"] = (f"Detected IP country {cc} differs from the stated country {a.expect.upper()}. "
                          "This runtime (or a VPN) is not in the user's country; prices would reflect the wrong market. "
                          "Run from the user's own machine/network or disconnect the VPN.")
        out["ask_user"] = True
    print(json.dumps(out))


main()
