# video-agent

A chat-driven video production pipeline: **Idea → Download sources → Edit →
Export**, run from VSCode with Claude Code as the operator. Human review
gates every step — see `CLAUDE.md` for the exact workflow contract Claude
Code follows in this repo.

## Requirements

- Python 3 (all scripts are plain-stdlib Python — no `pip install` needed)
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) on PATH (YouTube + Douyin downloads)
- [`ffmpeg`](https://ffmpeg.org/) on PATH (export, both orientations)
- Node/`npx` if you want to drive [hyperframe](https://hyperframes.heygen.com/introduction)
  for the edit step (`npx hyperframes preview|render`) — optional; export
  always goes through the ffmpeg fallback regardless.
- A CJK-capable font if you want Chinese captions to render correctly — set
  `video.caption_fontfile` in `config.json` to its path.

## Layout

```
video-agent (this repo)
  CLAUDE.md          # workflow contract for Claude Code
  config.json        # OS, hyperframe availability, video defaults
  pipeline.md         # live state: step + status per project, plus queue
  scripts/
    new_project.py    # step 1: scaffold projects/<slug>/
    download.py        # step 2: yt-dlp -> sources/<slug>/sources.json
    build_edit.py       # step 3: edl.json -> hyperframe composition(s)
    render.py           # step 4: edl.json -> ffmpeg dual-orientation export
    lib/common.py        # shared paths, JSON I/O, pipeline.md updater
  projects/<slug>/
    brief.md
    sources/            # downloaded clips + sources.json manifest
    edit/                # edl.json + edit/hyperframe/ composition(s)
    exports/              # final mp4s + thumbnails
  design_handoff_video_pipeline/  # original design reference (not production code)
```

## Quick start

```bash
python scripts/new_project.py my-slug "one-line idea"
# edit projects/my-slug/brief.md, present for review

python scripts/download.py my-slug --platform youtube --url <url>
# repeat per clip/query, present sources.json for review

# author projects/my-slug/edit/edl.json (source id, in/out, order, captions, music cue)
python scripts/build_edit.py my-slug
# optional: npx hyperframes preview projects/my-slug/edit/hyperframe/composition_vertical.html

python scripts/render.py my-slug both
# -> projects/my-slug/exports/my-slug_v.mp4, my-slug_h.mp4, thumbnails
```

## EDL format (`edit/<slug>/edl.json`)

```json
{
  "clips": [
    {"source_id": "abc123", "in": 0, "out": 2.5, "order": 1,
     "caption_zh": "...", "caption_en": "..."},
    {"source_id": "def456", "in": 5, "out": 12.5, "order": 2,
     "caption_zh": "...", "caption_en": "..."}
  ],
  "music": {"path": "path/to/music.mp3", "start": 0, "volume": 0.4}
}
```

`source_id` must match an `id` in that project's `sources/sources.json`.
Clips are concatenated in `order`; the first clip is the hook (keep it
≤2.5s). `render.py` renders straight from this file — `build_edit.py` /
hyperframe never need to run for export to work.
