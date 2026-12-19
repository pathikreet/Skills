#!/usr/bin/env python3
"""Pick the best available private-browsing option on this machine, in preference order.
Usage: browser_pick.py [--skip ID,ID] [--no-tor]
  --skip    options already blocked/CAPTCHAed for the current source
  --no-tor  drop the Tor-based options (Tor exits are in random countries, so fares may not reflect the
            user's own country; they are kept only as a fallback)
Prints JSON: {"choice": {...}|null, "ladder": [...], "notes": [...], "all": [...]}
Preference: 1 brave_private -> 2 brave_tor (fallback) -> 3 mullvad -> 4 librewolf -> 5 firefox_private
            -> 6 safari_private -> 7 chromium_incognito -> 8 tor_browser
Any VPN used must exit in the user's home country; verify with locale_check.py after connecting.
"""
import argparse, json, os, platform, shutil, sys
from pathlib import Path

SYS = platform.system()
PF = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]


def find(names, win=(), mac=()):
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    for rel in win:
        for root in PF:
            c = Path(root) / rel if root else None
            if c and c.exists():
                return str(c)
    for m in mac:
        if Path(m).exists():
            return m
    return None


def options():
    brave = find(["brave", "brave-browser", "brave-browser-stable"],
                 win=["BraveSoftware/Brave-Browser/Application/brave.exe"],
                 mac=["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"])
    mullvad = find(["mullvad-browser"], win=["Mullvad Browser/Browser/mullvadbrowser.exe"],
                   mac=["/Applications/Mullvad Browser.app/Contents/MacOS/mullvadbrowser"])
    libre = find(["librewolf"], win=["LibreWolf/librewolf.exe"],
                 mac=["/Applications/LibreWolf.app/Contents/MacOS/librewolf"])
    tor = find(["torbrowser-launcher", "tor-browser"], win=["Tor Browser/Browser/firefox.exe"],
               mac=["/Applications/Tor Browser.app/Contents/MacOS/firefox"])
    ff = find(["firefox"], win=["Mozilla Firefox/firefox.exe"], mac=["/Applications/Firefox.app/Contents/MacOS/firefox"])
    chrome = find(["google-chrome", "chromium", "msedge"], win=["Google/Chrome/Application/chrome.exe",
                  "Microsoft/Edge/Application/msedge.exe"], mac=["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"])
    safari = "/Applications/Safari.app" if SYS == "Darwin" and Path("/Applications/Safari.app").exists() else None
    return [
        ("brave_private", brave, [brave, "--incognito"] if brave else None, False,
         "Shields block third-party trackers and randomize the fingerprint; no history or cookies kept. Uses your own IP, so "
         "fares reflect your own country."),
        ("brave_tor", brave, [brave, "--incognito", "--tor"] if brave else None, True,
         "FALLBACK ONLY. Brave private window routed through Tor: hides your IP but the exit country is random. Accept a fare only if its "
         "displayed currency matches your country's currency, and label it 'via Tor, country unverified'."),
        ("mullvad", mullvad, [mullvad, "--private-window"] if mullvad else None, False,
         "Uniform fingerprint; uses your own IP. Any VPN must exit in your home country."),
        ("librewolf", libre, [libre, "--private-window"] if libre else None, False, "Hardened Firefox; uses your own IP."),
        ("firefox_private", ff, [ff, "--private-window"] if ff else None, False,
         "Enable strict Enhanced Tracking Protection and use containers."),
        ("safari_private", safari, ["open", "-a", "Safari"] if safari else None, False,
         "Use Private Browsing."),
        ("chromium_incognito", chrome, [chrome, "--incognito"] if chrome else None, False,
         "Last resort: incognito only clears local state, no tracker blocking."),
        ("tor_browser", tor, [tor] if tor else None, True, "Fallback only; same random-exit-country problem as brave_tor."),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", default="")
    ap.add_argument("--no-tor", action="store_true")
    a = ap.parse_args()
    skip = set(filter(None, a.skip.split(",")))
    ladder = [{"id": i, "path": p, "launch": l, "tor": t, "note": n}
              for i, p, l, t, n in options() if p and i not in skip and not (a.no_tor and t)]
    notes = []
    if not ladder:
        notes.append("No supported private browser found; ask the user to install Brave (or Mullvad Browser).")
    elif ladder[0]["id"] != "brave_private":
        notes.append("Brave not available; using the next option in the ladder.")
    print(json.dumps({"choice": ladder[0] if ladder else None, "ladder": [x["id"] for x in ladder], "notes": notes, "all": ladder}))


main()
