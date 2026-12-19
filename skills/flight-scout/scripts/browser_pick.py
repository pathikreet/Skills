#!/usr/bin/env python3
"""Pick the best available private-browsing option on this machine, in preference order.
Usage: browser_pick.py [--skip ID,ID]   (--skip = options already blocked for the current source)
Prints JSON: {"choice": {...}|null, "ladder": [...available options in order...], "notes": [...]}
Preference: 1 brave_tor (Brave private window with Tor) -> 2 mullvad -> 3 brave_private -> 4 librewolf
            -> 5 tor_browser -> 6 firefox_private -> 7 safari_private -> 8 chromium_incognito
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
        ("brave_tor", brave, [brave, "--incognito", "--tor"] if brave else None, False,
         "Private window routed through Tor. Not Tor Browser: fingerprinting protections are weaker. Exit IP/country is random; "
         "force INR / India point of sale and discard fares shown in another currency. Many OTAs and Google Flights may CAPTCHA or block Tor exits."),
        ("mullvad", mullvad, [mullvad, "--private-window"] if mullvad else None, True,
         "Uniform fingerprint; does not hide IP, so use with a VPN or per-session exit IP."),
        ("brave_private", brave, [brave, "--incognito"] if brave else None, True,
         "Fingerprint randomization and tracker blocking; does not hide IP, so use with a VPN."),
        ("librewolf", libre, [libre, "--private-window"] if libre else None, True, "Hardened Firefox; pair with a VPN."),
        ("tor_browser", tor, [tor] if tor else None, False, "Strongest anonymity but slow; same exit-blocking risk as brave_tor."),
        ("firefox_private", ff, [ff, "--private-window"] if ff else None, True, "Enable strict Enhanced Tracking Protection and use containers; pair with a VPN."),
        ("safari_private", safari, ["open", "-a", "Safari"] if safari else None, False,
         "Use Private Browsing with iCloud Private Relay on (needs iCloud+); plain Safari incognito does not hide IP."),
        ("chromium_incognito", chrome, [chrome, "--incognito"] if chrome else None, True,
         "Last resort: incognito only clears local state, no tracker blocking or IP masking."),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    skip = set(filter(None, a.skip.split(",")))
    ladder = [{"id": i, "path": p, "launch": l, "needs_vpn": v, "note": n}
              for i, p, l, v, n in options() if p and i not in skip]
    notes = []
    if not ladder:
        notes.append("No supported private browser found; ask the user to install Brave (or Mullvad Browser).")
    elif ladder[0]["id"] != "brave_tor":
        notes.append("Brave Tor window not available; using the next option in the ladder.")
    print(json.dumps({"choice": ladder[0] if ladder else None, "ladder": [x["id"] for x in ladder], "notes": notes, "all": ladder}))


main()
