# video-agent — working agreement for Claude Code

This repo is a chat-driven video production pipeline. You (Claude Code) act as
the operator: run the scripts, make decisions, and show results — the human
only approves or gives feedback. There is no app UI; `pipeline.md` plus chat
*is* the interface.

Environment (confirmed): runs on **macOS and Windows**. Windows users run the
Python scripts directly (`python scripts/...py`); there is no PowerShell/bash
duplication — everything mechanical lives in Python for portability.
**hyperframe** is available via `npx hyperframes` (see
https://hyperframes.heygen.com/introduction) and is used as the edit driver;
the ffmpeg path in `scripts/render.py` is the guaranteed fallback/export step
regardless of whether hyperframe is used for assembly.

## The 4 steps — gated, sequential, one project at a time

1. **Idea → brief.** Human gives a one-line idea. Produce `projects/<slug>/brief.md`:
   hook, structure (hook → setup → payoff), target duration, 4-6 concrete
   search queries split across YouTube and Douyin. Run
   `python scripts/new_project.py <slug> "<idea>"` to scaffold, then edit
   `brief.md` in place with the real content.
2. **Download sources.** For each query, use `yt-dlp` (YouTube directly;
   Douyin via pasted URLs or ask the human for links — Douyin search isn't
   reliably scriptable). Run `python scripts/download.py <project> --platform
   youtube|douyin --url <url>` per clip, or `--query "..."` for YouTube search.
   This dedupes and appends to `sources/<project>/sources.json`. Present the
   manifest as a table; the human unchecks clips they don't want — mark those
   `"selected": false` in `sources.json` before editing.
3. **Edit.** Author `edit/<project>/edl.json` (source id, in/out, order,
   caption text, music cue) per the brief — hook cuts ≤2.5s. Then run
   `python scripts/build_edit.py <project>` which:
   - generates a hyperframe composition (`edit/<project>/hyperframe/`) driven
     by the EDL, if `config.json` says hyperframe is available, so `npx
     hyperframes preview` / `render` can be used from that folder, AND
   - always keeps `edl.json` valid input for the ffmpeg fallback in step 4,
     so export never depends on hyperframe having actually run.
4. **Export.** Run `python scripts/render.py <project> both` to render, from
   the one EDL, both orientations via ffmpeg: vertical 1080x1920 (9:16) and
   horizontal 1920x1080 (16:9), h264, loudness normalized to -14 LUFS, zh+en
   captions burned in with 9:16-safe margins, output to
   `exports/<project>/<name>_v.mp4` / `_h.mp4` plus thumbnails. Pass `v` or
   `h` instead of `both` to render just one orientation.

## Gating rules (do not skip)

- After **every** step, stop and show the result (brief text, source table,
  edit summary/preview, exported files) in chat. Do not start the next step
  until the human approves.
- On feedback, **re-run only the current step** with the feedback applied —
  never redo earlier approved steps.
- On approval, auto-start the next step immediately.
- Update `pipeline.md` after every state change: step + status
  (`running` / `needs-review` / `approved`) per project.
- Queue: the human can say "queue: <idea>" to add another project without
  interrupting the current one. Process one project at a time, in queue
  order; append new queue entries to `pipeline.md`.

## Files or things you should never fabricate

- Do not invent yt-dlp/ffmpeg output — actually run the scripts and read
  their real output/manifest before reporting results.
- Do not mark a step `approved` in `pipeline.md` without an explicit human
  approval in chat.
