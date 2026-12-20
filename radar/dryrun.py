"""Dry run of chosen monitors against the live sources. Writes nothing.

Each source of the chosen monitors is fetched and normalised twice by the
collector's own code (observe, then diff_source against the first round), a
pause apart. A source that cannot be fetched is ERROR; one whose second fetch
differs from its first is MOVED, which for a page that nobody changed in the
meantime means it flaps and its normalisation needs work.

    python3 -m radar.dryrun --monitor exchange-notices --monitor issuer-specs

Exit 0 only when every source is BASELINE in round 1 and QUIET in round 2.
"""

import argparse
import sys
import time

from radar import collect
from radar import sources as S


def describe(obs):
    data = obs["data"]
    if data is None:
        return ""
    if "format" in data:
        if data["format"] == "pdf":
            return " (pdf, %d bytes)" % data["size"]
        return " (%s, %d lines)" % (data["format"], data["line_count"])
    return ""


def main(argv=None, fetch=None, sleep=None):
    parser = argparse.ArgumentParser(prog="radar.dryrun")
    parser.add_argument("--monitor", action="append", required=True, choices=S.MONITORS)
    parser.add_argument("--pause", type=float, default=5.0,
                        help="seconds between the two rounds (default 5)")
    args = parser.parse_args(argv)
    fetch = fetch or collect.fetch_default
    sleep = sleep or time.sleep

    chosen = [s for s in sorted(S.SOURCES, key=lambda s: s["id"])
              if s["monitor"] in args.monitor]
    first = {}
    counts = {"BASELINE": 0, "ERROR1": 0, "QUIET": 0, "MOVED": 0, "ERROR2": 0}
    for src in chosen:
        obs = collect.observe(src, fetch, sleep)
        first[src["id"]] = obs
        if obs["status"] == "OK":
            counts["BASELINE"] += 1
            print("round 1 %s: BASELINE%s" % (src["id"], describe(obs)))
        else:
            counts["ERROR1"] += 1
            print("round 1 %s: ERROR (%s)" % (src["id"], obs["error"]))
    if args.pause > 0:
        sleep(args.pause)
    for src in chosen:
        obs = collect.observe(src, fetch, sleep)
        before = first[src["id"]]
        if obs["status"] != "OK":
            counts["ERROR2"] += 1
            print("round 2 %s: ERROR (%s)" % (src["id"], obs["error"]))
            continue
        if before["status"] != "OK":
            counts["ERROR2"] += 1
            print("round 2 %s: ERROR (no round 1 observation to compare)" % src["id"])
            continue
        entry = {"id": src["id"], "kind": src["kind"], "data": obs["data"]}
        res = collect.diff_source(entry, before["data"], collect.monitor_regex(src["monitor"]),
                                  obs.get("lines"))
        if res["moved"]:
            counts["MOVED"] += 1
            detail = ""
            if "new_lines" in res:
                detail = " (%d new line(s), %d gone)" % (res["new_line_count"],
                                                         res["gone_line_count"])
                if res["new_lines"]:
                    detail += ": " + res["new_lines"][0]
            print(collect.asc("round 2 %s: MOVED%s" % (src["id"], detail)))
        else:
            counts["QUIET"] += 1
            print("round 2 %s: QUIET" % src["id"])
    print("dry run: %d source(s); round 1: %d BASELINE, %d ERROR; "
          "round 2: %d QUIET, %d MOVED, %d ERROR"
          % (len(chosen), counts["BASELINE"], counts["ERROR1"], counts["QUIET"],
             counts["MOVED"], counts["ERROR2"]))
    bad = counts["ERROR1"] + counts["ERROR2"] + counts["MOVED"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
