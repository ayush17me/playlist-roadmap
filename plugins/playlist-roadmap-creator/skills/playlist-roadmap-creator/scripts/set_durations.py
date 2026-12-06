#!/usr/bin/env python3
"""Fill in missing video durations in playlist.json.

Usage: set_durations.py <playlist.json> <durations.json>

durations.json maps a video id or video number to its length, as seconds or as
"m:ss" / "h:mm:ss" / "22 minutes, 46 seconds":
  {"yVdKa8dnKiE": "22:46", "2": 1324}

Use it when fetch_playlist.py reports missing durations and updating yt-dlp
doesn't help: read the lengths from the playlist page (e.g. in a browser) and
pass them in here.
"""
import json
import re
import sys


def secs(x):
    if isinstance(x, (int, float)):
        return int(x)
    s = str(x).strip()
    if re.fullmatch(r"\d+(:\d{1,2}){0,2}", s):
        out = 0
        for part in s.split(":"):
            out = out * 60 + int(part)
        return out
    total = 0
    for num, unit in re.findall(r"(\d+)\s*(hour|minute|second)", s):
        total += int(num) * {"hour": 3600, "minute": 60, "second": 1}[unit]
    if not total:
        raise ValueError(f"can't read a duration from {x!r}")
    return total


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    path = sys.argv[1]
    p = json.load(open(path))
    given = json.load(open(sys.argv[2]))
    by_id = {v["id"]: v for v in p["videos"]}
    by_n = {str(v["n"]): v for v in p["videos"]}
    unknown = []
    for k, val in given.items():
        v = by_id.get(k) or by_n.get(str(k))
        if v is None:
            unknown.append(k)
            continue
        v["duration"] = secs(val)
    p["total_seconds"] = sum(int(v.get("duration") or 0) for v in p["videos"])
    json.dump(p, open(path, "w"), ensure_ascii=False, indent=1)
    still = [v["n"] for v in p["videos"] if not v.get("duration")]
    print(f"updated {len(given) - len(unknown)} video(s); total now {p['total_seconds'] / 3600:.1f} h")
    if unknown:
        print(f"not in the playlist: {', '.join(map(str, unknown))}")
    if still:
        print(f"still missing durations: {', '.join(map(str, still))}")


if __name__ == "__main__":
    main()
