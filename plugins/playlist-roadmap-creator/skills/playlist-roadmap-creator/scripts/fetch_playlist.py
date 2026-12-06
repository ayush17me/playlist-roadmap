#!/usr/bin/env python3
"""Fetch a YouTube playlist's videos (titles, links, durations) with yt-dlp.

Usage: fetch_playlist.py <playlist-url> <out-dir> [--no-full]

Two passes, both automatic:
  1. a fast flat pass over the playlist for the order, video ids and titles
     (like `yt-dlp --flat-playlist --print "%(playlist_index)s | %(id)s | %(title)s"`)
  2. a full metadata pass, only for videos the flat pass gave no duration
     (like `yt-dlp --skip-download --print "%(duration)s"`), slower but reliable.
     --no-full turns it off.

It uses whichever yt-dlp is newest: the `yt-dlp` command or `python3 -m yt_dlp`.

Writes:
  <out-dir>/playlist.json  full data the page builder reads
  <out-dir>/titles.txt     compact numbered list for Claude to read when grouping phases
"""
import json
import os
import shutil
import subprocess
import sys
import time

BATCH = 25          # video links per full-metadata call


def fmt(sec):
    sec = int(sec or 0)
    h, m = divmod(sec // 60, 60)
    return f"{h}:{m:02d}:{sec % 60:02d}" if h else f"{m}:{sec % 60:02d}"


def find_ytdlp():
    """Return (command list, version) for the newest yt-dlp available, or (None, None)."""
    cands = []
    if shutil.which("yt-dlp"):
        cands.append(["yt-dlp"])
    cands.append([sys.executable, "-m", "yt_dlp"])
    if shutil.which("python3") and os.path.realpath(shutil.which("python3")) != os.path.realpath(sys.executable):
        cands.append(["python3", "-m", "yt_dlp"])
    best = (None, None)
    for c in cands:
        try:
            r = subprocess.run(c + ["--version"], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        v = r.stdout.strip()
        if r.returncode == 0 and v and (best[1] is None or v > best[1]):   # versions are YYYY.MM.DD
            best = (c, v)
    return best


def full_durations(ytdlp, ids):
    """Fetch durations for the given video ids with a full (non-flat) metadata pass."""
    out = {}
    for i in range(0, len(ids), BATCH):
        chunk = ids[i:i + BATCH]
        print(f"  full pass: videos {i + 1}-{i + len(chunk)} of {len(ids)}", flush=True)
        r = subprocess.run(
            ytdlp + ["--skip-download", "--ignore-errors", "--no-warnings", "--no-playlist",
                     "--print", "%(id)s\t%(duration)s"]
            + [f"https://www.youtube.com/watch?v={x}" for x in chunk],
            capture_output=True, text=True,
        )
        for line in r.stdout.splitlines():
            vid, _, d = line.partition("\t")
            try:
                out[vid.strip()] = int(float(d))
            except ValueError:
                pass
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    if len(args) != 2 or any(f != "--no-full" for f in flags):
        sys.exit(__doc__)
    url, out_dir = args
    ytdlp, version = find_ytdlp()
    if not ytdlp:
        sys.exit("yt-dlp is not installed. Install it (`python3 -m pip install -U yt-dlp`, "
                 "`brew install yt-dlp` or `pipx install yt-dlp`) and retry.")
    print(f"using {' '.join(os.path.basename(x) for x in ytdlp)} {version}")
    os.makedirs(out_dir, exist_ok=True)

    # pass 1: flat, fast
    res = subprocess.run(ytdlp + ["--flat-playlist", "-J", "--no-warnings", url],
                         capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"yt-dlp failed:\n{res.stderr.strip()[-800:]}")
    data = json.loads(res.stdout)
    if data.get("_type") != "playlist":
        sys.exit("That link is a single video, not a playlist. Ask for the playlist link (it contains `list=`).")

    videos, skipped = [], 0
    for e in data.get("entries") or []:
        if not e or not e.get("id") or not e.get("title") or e.get("title") in ("[Private video]", "[Deleted video]"):
            skipped += 1
            continue
        videos.append({
            "n": len(videos) + 1,
            "id": e["id"],
            "title": e["title"].strip(),
            "duration": int(e.get("duration") or 0),
        })
    if not videos:
        sys.exit("The playlist has no available videos.")

    # pass 2: full metadata, only where the flat pass gave no duration
    missing = [v["id"] for v in videos if not v["duration"]]
    if missing and "--no-full" not in flags:
        t0 = time.time()
        print(f"{len(missing)} video(s) have no duration in the flat listing; fetching them one by one")
        got = full_durations(ytdlp, missing)
        for v in videos:
            if not v["duration"] and got.get(v["id"]):
                v["duration"] = got[v["id"]]
        print(f"  filled {sum(1 for x in missing if got.get(x))} of {len(missing)} in {time.time() - t0:.0f}s")

    total = sum(v["duration"] for v in videos)
    no_dur = [v["n"] for v in videos if not v["duration"]]
    playlist = {
        "id": data.get("id"),
        "title": (data.get("title") or "Playlist").strip(),
        "channel": data.get("channel") or data.get("uploader") or "",
        "url": f"https://www.youtube.com/playlist?list={data.get('id')}",
        "total_seconds": total,
        "videos": videos,
    }
    with open(os.path.join(out_dir, "playlist.json"), "w") as f:
        json.dump(playlist, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "titles.txt"), "w") as f:
        f.write(f"{playlist['title']} | {playlist['channel']} | {len(videos)} videos | {total / 3600:.1f} h\n")
        for v in videos:
            f.write(f"{v['n']} | {fmt(v['duration'])} | {v['title']}\n")

    print(f"{playlist['title']} by {playlist['channel']}: {len(videos)} videos, {total / 3600:.1f} hours")
    if skipped:
        print(f"skipped {skipped} unavailable (private/deleted) video(s)")
    if no_dur:
        print(f"note: video(s) {', '.join(map(str, no_dur[:30]))}{' …' if len(no_dur) > 30 else ''} "
              f"still have no duration (premieres, live streams or blocked videos); they count as 0 min. "
              "Update yt-dlp (`python3 -m pip install -U yt-dlp`) and rerun, or read the lengths from "
              "the playlist page and apply them with scripts/set_durations.py")
    print(f"wrote {out_dir}/playlist.json and {out_dir}/titles.txt")


if __name__ == "__main__":
    main()
