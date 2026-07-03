# Paste this into Claude Code

Build a local video-production pipeline tool called **video-agent** that I drive from VSCode with you (Claude Code) as the agent.

## Pipeline (4 steps, gated by my review)

Idea → Download sources → Edit → Export. After EACH step, STOP and show me the result. I either approve (continue) or give feedback (redo that step with my feedback applied). Never run ahead of an approval.

1. **Idea → brief** — I give a one-line video idea. You produce a brief: hook, structure (hook → setup → payoff), target duration, and 4–6 concrete search queries split across YouTube and Douyin.
2. **Download sources** — Search and download candidate clips.
   - YouTube: `yt-dlp` (best ≤1080p or 4K if available, mp4).
   - Douyin: `yt-dlp` with Douyin URLs I paste, or a douyin-downloader fallback — ask me for links if search isn't scriptable.
   - Save to `sources/<project>/`, write a `sources.json` manifest (id, platform, title, duration, resolution, path). Dedupe. Present the list; I'll uncheck clips before you proceed.
3. **Edit — hyperframe** — Drive hyperframe (my editor) to assemble the cut. If hyperframe has a CLI/API use it; otherwise generate an edit decision list (EDL/JSON: source id, in/out, order, caption text, music cue) that hyperframe can import, plus an ffmpeg fallback that renders the same cut list directly. Pacing: hook cuts ≤2.5s. Burn zh+en captions with 9:16-safe margins.
4. **Export** — Render BOTH orientations from the one edit via ffmpeg:
   - Vertical 1080×1920 (9:16) for Douyin/Shorts
   - Horizontal 1920×1080 (16:9) for YouTube
   - h264, loudness −14 LUFS, output to `exports/<project>/<name>_v.mp4` and `_h.mp4`, plus thumbnails.

## Project structure

```
video-agent/
  projects/<slug>/
    brief.md
    sources/         # downloaded clips + sources.json
    edit/            # EDL json + hyperframe project
    exports/         # final mp4s + thumbnails
  pipeline.md        # state file: current step + status per project
```

## Workflow rules

- Track state in `pipeline.md` per project: step + status (running / needs-review / approved).
- Support a queue: multiple ideas, processed one at a time, single command to add ("queue: <idea>").
- Everything scripted and re-runnable: `scripts/download.sh`, `scripts/render.sh <project> <v|h>` etc.
- Minimal or no UI — the workflow IS the interface. Talk to me in chat; a status table in `pipeline.md` is enough. (An HTML mockup of the intended flow is in `Video Pipeline.dc.html` in this folder — match its flow, not its pixels.)

Start by asking me: which OS, whether hyperframe has a CLI/API, and my first idea.
