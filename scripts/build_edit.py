#!/usr/bin/env python3
"""Turn edit/<project>/edl.json into a hyperframe composition.

edl.json is the single source of truth for the cut (source id, in/out, order,
captions, music cue). This script never renders video itself — it only
generates the hyperframe HTML composition for `npx hyperframes preview` /
`render`. The ffmpeg fallback in scripts/render.py reads edl.json directly
and does not depend on this step having run.

Usage:
    python scripts/build_edit.py <project>
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (  # noqa: E402
    require_project,
    edit_dir,
    edl_path,
    sources_manifest_path,
    read_json,
    load_config,
)

HTML_TEMPLATE = """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>{project} — hyperframe composition</title>
  <style>
    body {{ margin: 0; background: #000; }}
    .safe-caption {{
      position: absolute;
      left: 8%;
      right: 8%;
      bottom: 12%; /* 9:16-safe margin, clear of Douyin/Shorts UI overlays */
      text-align: center;
      font-family: sans-serif;
      font-size: 5vh;
      color: #fff;
      text-shadow: 0 2px 6px rgba(0,0,0,0.8);
    }}
  </style>
</head>
<body data-composition-id="{project}" data-width="{width}" data-height="{height}">
{clips}
{music}
</body>
</html>
"""

CLIP_TEMPLATE = """  <div data-track-index="0" data-start="{start}" data-duration="{duration}" style="position:absolute;inset:0;">
    <video class="clip" src="{src}" data-start="{start}" data-duration="{duration}"
           style="width:100%;height:100%;object-fit:cover;"></video>
    <div class="safe-caption" data-start="{start}" data-duration="{duration}">
      <div>{caption_zh}</div>
      <div>{caption_en}</div>
    </div>
  </div>"""

MUSIC_TEMPLATE = """  <audio class="clip" src="{path}" data-start="{start}" data-volume="{volume}"></audio>"""


def build_composition(project: str, orientation: str, width: int, height: int) -> str:
    edl = read_json(edl_path(project), None)
    if edl is None:
        raise SystemExit(f"No EDL found at {edl_path(project)} — author it first.")
    manifest = read_json(sources_manifest_path(project), [])
    by_id = {s["id"]: s for s in manifest}

    clips_sorted = sorted(edl["clips"], key=lambda c: c["order"])

    hook = clips_sorted[0] if clips_sorted else None
    if hook and (hook["out"] - hook["in"]) > 2.5:
        print(
            f"warning: hook cut is {hook['out'] - hook['in']:.1f}s, over the 2.5s pacing rule",
            file=sys.stderr,
        )

    cursor = 0.0
    clip_html = []
    for c in clips_sorted:
        source = by_id.get(c["source_id"])
        if source is None:
            raise SystemExit(f"edl.json references unknown source_id {c['source_id']!r}")
        duration = c["out"] - c["in"]
        clip_html.append(CLIP_TEMPLATE.format(
            start=cursor,
            duration=duration,
            src=source["path"],
            caption_zh=c.get("caption_zh", ""),
            caption_en=c.get("caption_en", ""),
        ))
        cursor += duration

    music_html = ""
    music = edl.get("music")
    if music:
        music_html = MUSIC_TEMPLATE.format(
            path=music["path"], start=music.get("start", 0), volume=music.get("volume", 0.5)
        )

    return HTML_TEMPLATE.format(
        project=f"{project}-{orientation}",
        width=width, height=height,
        clips="\n".join(clip_html),
        music=music_html,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    args = parser.parse_args()

    require_project(args.project)
    config = load_config()
    hf_dir = edit_dir(args.project) / "hyperframe"
    hf_dir.mkdir(parents=True, exist_ok=True)

    for orientation, dims in (("vertical", config["video"]["vertical"]),
                              ("horizontal", config["video"]["horizontal"])):
        html = build_composition(args.project, orientation, dims["width"], dims["height"])
        out_path = hf_dir / f"composition_{orientation}.html"
        out_path.write_text(html, encoding="utf-8")
        print(f"wrote {out_path}")

    if config["hyperframe"]["available"]:
        print(
            "\nPreview with hyperframe, e.g.:\n"
            f"  npx hyperframes preview {hf_dir / 'composition_vertical.html'}\n"
            f"  npx hyperframes preview {hf_dir / 'composition_horizontal.html'}\n"
        )
    print("EDL remains the source of truth for scripts/render.py (ffmpeg export).")


if __name__ == "__main__":
    main()
