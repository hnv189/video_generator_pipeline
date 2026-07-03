# Handoff: video-agent pipeline

## Overview
A Claude-driven video production pipeline run from VSCode: idea → download sources (YouTube/Douyin) → edit with hyperframe → export vertical (9:16) + horizontal (16:9). Human review gate after every step.

## What's in this folder
- **PROMPT.md** — the prompt to paste into Claude Code. This is the main artifact; it describes the real implementation (yt-dlp, ffmpeg, hyperframe/EDL, project structure, review gates).
- **Video Pipeline.dc.html** — an HTML **design reference / prototype** of the intended workflow. It is not production code. It shows the step states (locked → ready → running → needs-review → approved), the approve/request-changes loop, source selection, and dual-format export. Recreate the *flow*, not the pixels — the real tool can be chat + a `pipeline.md` status file, or a minimal webview if desired.

## Fidelity
Low-fi on visuals, high-fi on **workflow**: step order, review gating, feedback-rerun loop, source checkboxes, and dual export are the contract.

## Key behaviors (from the prototype)
- Steps run sequentially; each ends in "needs review" with Approve / Request changes + comment.
- Feedback re-runs only the current step with the comment applied.
- Approving auto-starts the next step.
- Sources are individually deselectable before editing.
- Export renders 9:16 and 16:9 from one edit; either can be toggled off.
- Optional queue of multiple ideas, processed one at a time.
