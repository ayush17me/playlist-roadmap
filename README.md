# Playlist Roadmap Creator

A Claude Code skill that turns any YouTube playlist into a study roadmap you can actually finish.

Paste a playlist link and Claude builds a page that tells you which stage you're in, what to watch next and when you'll finish.

![A roadmap for a 28-video LangGraph course: an 8-phase bar sized by time, progress, and the next video to watch](docs/roadmap-header.png)

## What you get

- The videos grouped into 5 to 12 topic phases, each with a one-line goal
- A practice task after each video, with minutes you can edit
- A day-by-day plan that packs videos and practice into the hours you can give each day
- Checkboxes, a Skip button per video, time left and a finish date
- Progress saved in your browser, so you just reopen the file next time

Change the hours a day or the playback speed and the plan re-packs instantly.

![The day-by-day plan, with finished videos struck through and today's card outlined](docs/roadmap-day-plan.png)

## Requirements

- [Claude Code](https://claude.com/claude-code)
- Python 3.8 or newer
- [yt-dlp](https://github.com/yt-dlp/yt-dlp), kept up to date:

  ```bash
  python3 -m pip install -U yt-dlp
  ```

  On Windows, use `py` in place of `python3`.

## Install

Pick whichever way matches how you use Claude. All of them install the same skill.

### In the Claude desktop app

1. Open **Settings**, then **Plugins**.
2. Click **Add** at the top right, choose the option to add a marketplace, and enter:

   ```
   ayush17me/playlist-roadmap
   ```

3. Find **playlist-roadmap-creator** in the list and install it.
4. Start a new session in the **Code** tab so it picks up the skill.

### In Claude Code in a terminal

Add this repository as a plugin marketplace, then install the plugin:

```
/plugin marketplace add ayush17me/playlist-roadmap
```

```
/plugin install playlist-roadmap-creator@playlist-roadmap
```

Start a new session afterwards so Claude picks up the skill.

### Install by hand

Download `playlist-roadmap-creator-v3.zip` from the [latest release](https://github.com/ayush17me/playlist-roadmap/releases/latest) and unzip it into your skills folder:

```bash
mkdir -p ~/.claude/skills
unzip ~/Downloads/playlist-roadmap-creator-v3.zip -d ~/.claude/skills/
```

On Windows (PowerShell):

```powershell
Expand-Archive "$env:USERPROFILE\Downloads\playlist-roadmap-creator-v3.zip" "$env:USERPROFILE\.claude\skills"
```

Check that `~/.claude/skills/playlist-roadmap-creator/SKILL.md` exists, then start a new Claude Code session.

## Use it

Open Claude Code in the folder where you want the roadmap saved and paste a playlist link:

```
Make a study roadmap from this playlist: https://www.youtube.com/playlist?list=...
```

Claude asks how many hours a day you can give and your playback speed, groups the videos into phases, writes the practice tasks and opens `roadmap.html` in your browser.

You don't need to name the skill. "Help me finish this course" or "how long will this playlist take me" work too. The link must contain `list=`.

To change the phases or tasks later, ask Claude in the same folder, for example "split the Graphs phase in two". Your ticks are kept.

## How it works

1. `fetch_playlist.py` reads the playlist with yt-dlp. A fast pass gets every video's title and link, then a slower pass fills in any lengths the first one missed. It uses whichever yt-dlp on your computer is newest.
2. Claude reads the titles and writes `phases.json`: the phases, a takeaway and practice task per video, and three study tips for this playlist.
3. `build_roadmap.py` turns that into one self-contained `roadmap.html`. It needs no server and has no tracking.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Claude doesn't use the skill | Start a new session. For a manual install, check `SKILL.md` is directly inside `~/.claude/skills/playlist-roadmap-creator/`. |
| "yt-dlp failed", or videos show 0 minutes | Update yt-dlp with `python3 -m pip install -U yt-dlp` and ask Claude to try again |
| Private playlist | Only public or unlisted playlists can be read |
| Progress disappeared | Progress is saved per browser. Open the page in the browser you used before. |

## License

[MIT](LICENSE)
