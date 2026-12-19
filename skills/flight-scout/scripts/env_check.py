#!/usr/bin/env python3
"""Detect whether the cache can survive between turns.
Usage: env_check.py [--expect-prior]
  Pass --expect-prior when this is NOT the first turn of the conversation.
Output JSON: {"persistent": true|false|"unknown", "mode": "multi-turn|single-turn", "reasons": [...], "warning": str|null}
A sentinel in .flight_scout/ proves persistence on later turns; first-turn detection is heuristic only.
"""
import argparse, json, os, time, uuid
from pathlib import Path

WARN = ("Cache-based protection against repeated searches only works on a persistent filesystem "
        "(your laptop, or a persistent sandbox such as Perplexity Computer or Claude remote runs). "
        "This environment looks short-lived, so run everything in ONE turn and keep the exported cache "
        "JSON to paste back next time.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect-prior", action="store_true")
    a = ap.parse_args()
    d = Path(".flight_scout")
    d.mkdir(exist_ok=True)
    s = d / "sentinel.json"
    reasons = []
    cwd = str(Path.cwd().resolve())
    home = os.environ.get("HOME", "")
    if cwd.startswith(("/tmp", "/var/tmp")):
        reasons.append("working directory is under /tmp")
    if home.startswith("/tmp"):
        reasons.append("HOME is under /tmp")
    if os.path.exists("/.dockerenv") or os.environ.get("KUBERNETES_SERVICE_HOST"):
        reasons.append("running in a container (persistence depends on a mounted volume)")
    try:
        probe = d / ".w"
        probe.write_text("x")
        probe.unlink()
    except OSError:
        reasons.append("directory not writable")
    had = s.exists()
    if not had:
        s.write_text(json.dumps({"run": str(uuid.uuid4()), "created": time.time()}))
    if a.expect_prior and not had:
        persistent, reasons = False, ["sentinel from an earlier turn is missing: filesystem was reset"] + reasons
    elif had:
        persistent = True
    else:
        persistent = "unknown" if reasons else True
        persistent = False if any("not writable" in r for r in reasons) else persistent
    warn = WARN if persistent is not True else None
    print(json.dumps({"persistent": persistent, "mode": "multi-turn" if persistent is True else "single-turn",
                      "reasons": reasons, "warning": warn}))


main()
