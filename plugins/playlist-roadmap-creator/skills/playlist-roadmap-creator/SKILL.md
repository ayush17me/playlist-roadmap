---
name: playlist-roadmap-creator
description: Turn any YouTube playlist link into a personal study roadmap page, with the videos grouped into phases, a practice task after each video, a day-by-day sprint plan, checkboxes for videos and tasks, progress, time left and a finish date based on how many hours a day the person can give. Use it whenever someone shares a YouTube playlist (a link with `list=`) and wants to plan, finish, track or "actually complete" it, e.g. a DSA / placement prep series, a course, a tutorial or lecture playlist, or says things like "make a roadmap from this playlist", "how long will this playlist take me", "help me finish this course", even if they don't say "roadmap".
---

# Playlist roadmap creator

People start long playlists (a 300-video DSA course, a semester of lectures) and stall at 20–30% because the list is just a wall of titles: no sense of stages, no idea how far along they are, no date to aim for. This skill turns the playlist into a page that answers three things at a glance: **what stage am I in, what do I watch next, and when will I finish.**

You do the part that needs judgment (grouping the videos into sensible phases). The scripts do the rest (fetching the playlist and building the page), so every roadmap looks and behaves the same.

## Steps

### 1. Get the playlist
Run the fetch script with the person's link and a working folder (use a folder named after the playlist in the current directory, e.g. `./striver-a2z-roadmap/`):

```bash
python3 <skill-dir>/scripts/fetch_playlist.py "<playlist-url>" <out-dir>
```

It needs `yt-dlp`, and uses whichever copy is newest: the `yt-dlp` command or `python3 -m yt_dlp` (a machine often has an old one on the PATH and a newer one in Python). If neither is installed, the script says how to install it. A link to a single video that is part of a playlist works too, as long as it contains `list=`. If the person gave a plain video link, ask for the playlist link.

Fetching runs in two passes on its own: a fast flat pass over the playlist for the order, video ids (the links) and titles, then a full metadata pass only for videos that came back without a duration. The second pass takes a second or two per video, so on a big playlist with many gaps tell the person it may take a few minutes. `--no-full` skips it.

The script prints the size (videos, total hours) and writes `titles.txt`, one line per video: `n | duration | title`.

If durations are still missing after both passes (premieres, live streams, blocked videos), offer to update yt-dlp (`python3 -m pip install -U yt-dlp`, `brew upgrade yt-dlp` or `pipx upgrade yt-dlp`) and rerun. If that isn't possible, open the playlist page in a browser, read each video's length, write them to a JSON file (`{"<video id or n>": "22:46", ...}`) and run:

```bash
python3 <skill-dir>/scripts/set_durations.py <out-dir>/playlist.json <durations.json>
```

### 2. Ask about pace (one quick question)
Ask how many hours a day they can give and what playback speed they use. Defaults if they don't care: **2 hours/day, 1x**. Don't ask anything else; they can change both on the page later.

### 3. Group the videos into phases
Read `titles.txt` and write `<out-dir>/phases.json`. This is the core of the skill, so take care:

- **Phases follow the subject, not equal chunks.** For a DSA course that means things like "Foundations (C++, STL, complexity)", "Arrays & Hashing", "Binary Search", "Recursion & Backtracking", "Linked Lists", "Stacks & Queues", "Trees", "Graphs", "Dynamic Programming". Read the titles: series prefixes such as `L12.`, `G-26.`, `DP 14` usually mark a topic.
- **Aim for 5–12 phases.** Fewer than 5 is barely a roadmap; more than 12 is another wall. Very long topics can split ("Graphs I: traversal" / "Graphs II: shortest paths").
- **Keep playlist order** (`from`/`to` ranges) unless the playlist is clearly jumbled. Then list explicit `videos` so each phase holds one topic.
- **Every video goes in exactly one phase**, intros and "how to use this course" videos included (put them in the first phase). The build script refuses gaps and duplicates and tells you which numbers to fix.
- **Each phase gets a one-line `goal`** saying what the person can do after it ("Solve any binary-search-on-answer problem"), not a list of titles.

### 4. Add the study layer
In the same `phases.json`, add what turns a watch list into a study plan:

- **`headline`**: the outcome, in a few words ("Master recursion & backtracking", "Build and ship an ML API with FastAPI"). The page appends "in N days".
- **`videos`**, keyed by video number, each with:
  - `label`: a short name for the day cards ("L9 · Combination Sum II"). It defaults to the title up to the first `|`.
  - `takeaway`: one line on what the video teaches.
  - `tasks`: practice to do after watching, as `["task", minutes]`. Make them concrete: for DSA, the actual problem the video solves (with its LeetCode/GfG name and number); for a code-along course, the thing to build ("POST /create with a computed BMI"); for lectures, a question to answer or a small exercise. Typical minutes: 15 for a warm-up, 20–30 for a medium problem or small build, 35–40 for a hard problem or a deployment. Mark extras with "Stretch:". Tasks count toward the daily plan, so be realistic.
  For playlists up to ~60 videos, give every video a label, takeaway and task. For longer ones, prioritise tasks on the videos that introduce a new pattern or problem, and skip intros and recap videos.
- **`tips`** supplies two short cards for “Before you start”. Use plain, friendly language and at most 30 words per card. Explain what the learner will build or learn, then give a concrete first step for this playlist. The template adds a third card explaining the tracker.
- **`after`**: 1–3 next steps once the playlist is done (what to re-solve from scratch, which playlist comes next).
- **`done`**: one line for when everything is ticked off.

```json
{
  "headline": "Master recursion & backtracking",
  "phases": [
    {"name": "Recursion basics", "goal": "Trace any recursion tree and write both recursion styles", "from": 1, "to": 5},
    {"name": "Subsequences", "goal": "Use the pick / not-pick pattern", "from": 6, "to": 7}
  ],
  "videos": {
    "1": {"label": "Re 1 · Intro", "takeaway": "Base case, recursion tree and stack space.",
          "tasks": [["Print 1..N using recursion", 15]]},
    "10": {"label": "L8 · Combination Sum", "takeaway": "Reuse an element by staying on the index.",
           "tasks": [["Combination Sum (LC 39)", 25]]}
  },
  "tips": [
    {"title": "What you’ll learn", "text": "You’ll trace recursive calls, then use them to find subsequences and solve backtracking problems."},
    {"title": "Where to start", "text": "Draw the calls for n = 3 before you write any code. Mark where each call returns."}
  ],
  "after": ["Re-solve Subsets II and N-Queens from a blank file a week later."],
  "done": "Re-solve the hardest problems from scratch, then start the DP playlist."
}
```

### 5. Build the page and open it
```bash
python3 <skill-dir>/scripts/build_roadmap.py <out-dir>/playlist.json <out-dir>/phases.json <out-dir>/roadmap.html --hours-per-day 2 --speed 1
open <out-dir>/roadmap.html        # macOS; on Linux use xdg-open, on Windows start
```

The script prints the plan length (video hours + practice hours → days). The page is one self-contained HTML file:
- a header with the headline ("… in N days"), a phase bar where each phase's width matches the time it takes (with which days it falls on), a progress sentence (videos watched, tasks done, time left, today's day and finish date), and the next video scheduled for today or a completion message
- a day-by-day plan: day cards packing videos and their practice into the daily hours (showing the days around today, with a button for all of them), with hours-per-day and speed controls that re-pack it live
- a collapsed “Before you start” section above Phase overview that explains the roadmap and tracker
- a section per phase with its goal and each video: checkbox, YouTube link, length, a Skip button (drops the video and its tasks from the plan), its takeaway, and task chips with a checkbox and editable minutes
- ticks, skips, edited minutes and pace saved in that browser, so the file can simply be reopened later

### Scheduling behavior

Keep the calendar and day cards tied to the saved plan start date. Today advances at local midnight. Checking or unchecking a video or practice task updates progress and study history without changing assignments or the target date. A day completed early stays complete when its date arrives. “Set as today” shifts the entire schedule to align a chosen day with today.

Skip excludes a video and its tasks, repacks the plan and may move the finish date earlier. Restore includes them again. An unchecked video stays pending after its date passes. Pace and practice-time edits also repack the plan. When updating an existing tracker, preserve its playlist ID, item numbering, task order and storage keys. If it lacks a saved start date, initially align today with the first unfinished video’s day.

### 6. Reply briefly
Give the person the file path, the phase list (name + video count + hours), and the headline: "**N videos, H h of video + P h of practice → about D days at X h/day**". Mention that the tasks are suggestions they can edit or skip. Point them to the first video. Keep it short; the page is the deliverable.

## Edge cases
- **Very short playlists (under ~15 videos):** 2–4 phases is fine; don't force more.
- **Missing durations** (premieres, some private uploads): the fetch script reports them and counts them as 0 minutes; mention it if it's more than a couple.
- **Unavailable videos** (private or deleted) are skipped automatically and numbering stays continuous.
- **Changing phases or tasks later:** edit `phases.json` and rerun step 5. Progress is stored by video number (and task position) per playlist in the browser, so re-grouping keeps what was ticked off.
