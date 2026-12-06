#!/usr/bin/env python3
"""Build the interactive roadmap page from playlist.json + phases.json.

Usage: build_roadmap.py <playlist.json> <phases.json> <out.html> [--hours-per-day 2] [--speed 1]

phases.json (only "phases" is required; everything else makes the page better):
{
  "headline": "Master recursion & backtracking",      # hero title; the page appends "in N days"
  "phases": [
    {"name": "Foundations", "goal": "C++, STL and complexity so the rest makes sense", "from": 1, "to": 6},
    {"name": "Graphs", "goal": "...", "videos": [150, 151, 152]}      # explicit list also allowed
  ],
  "videos": {                                          # optional, keyed by video number
    "1": {"label": "Re 1 · Intro",                     # short name for the day cards
          "takeaway": "Base case, recursion tree, stack space.",
          "tasks": [["Fibonacci Number (LC 509)", 15]]}  # [practice task, minutes]
  },
  "tips":  [{"title": "Draw the tree first", "text": "..."}],   # 0 or 3 study tips
  "after": ["What to do once the playlist is finished"],
  "done":  "Message shown when every video is ticked off"
}
Video numbers are the `n` values from titles.txt. Every video must land in exactly one phase.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "roadmap_template.html")


def short_label(title):
    t = re.split(r"\s+[|]\s+", title)[0].strip()
    return t if len(t) <= 42 else t[:40].rstrip() + "…"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist")
    ap.add_argument("phases")
    ap.add_argument("out")
    ap.add_argument("--hours-per-day", type=float, default=2.0)
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()

    playlist = json.load(open(a.playlist))
    spec = json.load(open(a.phases))
    by_n = {v["n"]: v for v in playlist["videos"]}
    n_max = len(playlist["videos"])
    extra = {int(k): v for k, v in (spec.get("videos") or {}).items()}

    seen, phases, errors = {}, [], []
    for i, p in enumerate(spec.get("phases", []), 1):
        if "videos" in p:
            ns = [int(x) for x in p["videos"]]
        elif "from" in p and "to" in p:
            ns = list(range(int(p["from"]), int(p["to"]) + 1))
        else:
            errors.append(f"phase {i} ('{p.get('name')}') needs from/to or videos")
            continue
        for n in ns:
            if n not in by_n:
                errors.append(f"phase {i} lists video {n}, but the playlist has 1..{n_max}")
            elif n in seen:
                errors.append(f"video {n} is in phase {seen[n]} and phase {i}")
            else:
                seen[n] = i
        rows = []
        for n in ns:
            if n not in by_n:
                continue
            v, x = by_n[n], extra.get(n, {})
            tasks = []
            for t in x.get("tasks") or []:
                try:
                    tasks.append([str(t[0]), max(0, int(t[1]))])
                except (IndexError, TypeError, ValueError):
                    errors.append(f"video {n}: each task must be [\"text\", minutes], got {t!r}")
            rows.append([v["title"], v["id"], int(v.get("duration") or 0),
                         x.get("label") or short_label(v["title"]), x.get("takeaway", ""), tasks, n])
        phases.append({"n": p.get("name", f"Phase {i}"), "why": p.get("goal", ""), "v": rows})
    missing = [n for n in by_n if n not in seen]
    if missing:
        errors.append(f"videos not in any phase: {compress(missing)}")
    unknown = [n for n in extra if n not in by_n]
    if unknown:
        errors.append(f"\"videos\" has entries for numbers not in the playlist: {compress(unknown)}")
    if errors:
        sys.exit("phases.json problems:\n  - " + "\n  - ".join(errors))

    no_dur = [v["n"] for v in playlist["videos"] if not v.get("duration")]
    notes = []
    if no_dur:
        notes.append(f"YouTube gave no duration for video(s) {compress(no_dur)}, so they count as 0 minutes in the plan.")
    if any(r[5] for p in phases for r in p["v"]):
        notes.append("The practice tasks and their minutes are suggestions, not part of the playlist.")

    data = {
        "playlist": {k: playlist.get(k, "") for k in ("id", "title", "channel", "url")},
        "headline": spec.get("headline") or f"Finish {playlist['title']}",
        "phases": phases,
        "tips": spec.get("tips") or [],
        "after": spec.get("after") or [],
        "done": spec.get("done") or "",
        "notes": notes,
        "defaults": {"h": a.hours_per_day, "s": a.speed},
    }
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = open(TEMPLATE).read().replace("__ROADMAP_DATA__", blob).replace("__PAGE_TITLE__", esc(data["headline"]) + " · Roadmap")
    with open(a.out, "w") as f:
        f.write(html)

    vid = sum(int(v.get("duration") or 0) for v in playlist["videos"])
    prac = sum(t[1] * 60 for p in phases for r in p["v"] for t in r[5])
    budget = a.hours_per_day * 3600
    days, t = 0, 0.0          # same packing as the page: a day may run 10% over
    for p in phases:
        for r in p["v"]:
            w = r[2] / a.speed + sum(x[1] * 60 for x in r[5])
            if t and t + w > budget * 1.1:
                days, t = days + 1, 0.0
            t += w
    days += 1 if t else 0
    print(f"wrote {a.out}: {len(phases)} phases, {n_max} videos, {vid / 3600:.1f} h of video"
          + (f" + {prac / 3600:.1f} h of practice" if prac else "")
          + f" -> {days} days at {a.hours_per_day:g} h/day, {a.speed:g}x")


def compress(ns):
    ns, out, i = sorted(ns), [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append(str(ns[i]) if i == j else f"{ns[i]}-{ns[j]}")
        i = j + 1
    return ", ".join(out)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


if __name__ == "__main__":
    main()
