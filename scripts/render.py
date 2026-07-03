#!/usr/bin/env python3
"""Render the final export(s) directly from edl.json via ffmpeg.

This is the guaranteed export path: it does not depend on hyperframe having
run. Renders vertical (9:16) and/or horizontal (16:9) from the same cut,
h264, loudness-normalized to -14 LUFS, zh+en captions burned in with
9:16-safe margins, plus a thumbnail per orientation.

Usage:
    python scripts/render.py <project> both      # default
    python scripts/render.py <project> v
    python scripts/render.py <project> h
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (  # noqa: E402
    require_project,
    edl_path,
    exports_dir,
    sources_manifest_path,
    read_json,
    load_config,
)

ORIENTATIONS = {
    "v": "vertical",
    "h": "horizontal",
}


def escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "’")
        .replace("%", "\\%")
    )


def build_clip_plan(project: str):
    edl = read_json(edl_path(project), None)
    if edl is None:
        raise SystemExit(f"No EDL found at {edl_path(project)} — author it first.")
    manifest = read_json(sources_manifest_path(project), [])
    by_id = {s["id"]: s for s in manifest}

    clips_sorted = sorted(edl["clips"], key=lambda c: c["order"])
    if clips_sorted and (clips_sorted[0]["out"] - clips_sorted[0]["in"]) > 2.5:
        print(
            f"warning: hook cut is {clips_sorted[0]['out'] - clips_sorted[0]['in']:.1f}s, "
            "over the 2.5s pacing rule",
            file=sys.stderr,
        )

    cursor = 0.0
    plan = []
    for c in clips_sorted:
        source = by_id.get(c["source_id"])
        if source is None:
            raise SystemExit(f"edl.json references unknown source_id {c['source_id']!r}")
        duration = c["out"] - c["in"]
        plan.append({
            "path": source["path"],
            "in": c["in"],
            "out": c["out"],
            "duration": duration,
            "start": cursor,
            "caption_zh": c.get("caption_zh", ""),
            "caption_en": c.get("caption_en", ""),
        })
        cursor += duration
    return plan, edl.get("music"), cursor


def build_filter_complex(plan, music, width: int, height: int, fps: int, fontfile: str | None = None) -> tuple[str, list[str]]:
    parts = []
    v_labels = []
    a_labels = []
    n_sources = len(plan)

    for i, clip in enumerate(plan):
        parts.append(
            f"[{i}:v]trim=start={clip['in']}:end={clip['out']},setpts=PTS-STARTPTS,"
            f"scale=w={width}:h={height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},fps={fps},format=yuv420p,setsar=1[v{i}]"
        )
        parts.append(
            f"[{i}:a]atrim=start={clip['in']}:end={clip['out']},asetpts=PTS-STARTPTS[a{i}]"
        )
        v_labels.append(f"[v{i}]")
        a_labels.append(f"[a{i}]")

    concat_inputs = "".join(f"{v}{a}" for v, a in zip(v_labels, a_labels))
    parts.append(f"{concat_inputs}concat=n={n_sources}:v=1:a=1[vcat][acat]")

    # Burn captions within the 9:16/16:9-safe bottom margin.
    v_stream = "[vcat]"
    for i, clip in enumerate(plan):
        drawtexts = []
        if clip["caption_zh"]:
            drawtexts.append((clip["caption_zh"], 0.82))
        if clip["caption_en"]:
            drawtexts.append((clip["caption_en"], 0.90))
        for text, y_frac in drawtexts:
            label_out = f"cap{i}_{int(y_frac * 100)}"
            enable = f"between(t\\,{clip['start']}\\,{clip['start'] + clip['duration']})"
            fontfile_part = f"fontfile='{fontfile}':" if fontfile else ""
            parts.append(
                f"{v_stream}drawtext={fontfile_part}text='{escape_drawtext(text)}':"
                f"fontcolor=white:fontsize=h/18:borderw=3:bordercolor=black@0.7:"
                f"x=(w-text_w)/2:y=h*{y_frac}:enable='{enable}'[{label_out}]"
            )
            v_stream = f"[{label_out}]"

    final_v = v_stream.strip("[]")
    final_a = "acat"

    if music:
        music_idx = n_sources
        vol = music.get("volume", 0.5)
        delay_ms = int(music.get("start", 0) * 1000)
        parts.append(
            f"[{music_idx}:a]volume={vol},adelay={delay_ms}|{delay_ms}[music]"
        )
        parts.append(
            f"[{final_a}][music]amix=inputs=2:duration=first:dropout_transition=2,"
            f"loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )
    else:
        parts.append(f"[{final_a}]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

    filter_complex = ";\n".join(parts)
    return filter_complex, [f"[{final_v}]", "[aout]"]


def render_orientation(project: str, orientation: str, width: int, height: int, fps: int, fontfile: str | None) -> Path:
    plan, music, _total = build_clip_plan(project)
    filter_complex, out_labels = build_filter_complex(plan, music, width, height, fps, fontfile)

    inputs = []
    for clip in plan:
        inputs += ["-i", clip["path"]]
    if music:
        inputs += ["-i", music["path"]]

    out_dir = exports_dir(project)
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "v" if orientation == "vertical" else "h"
    out_path = out_dir / f"{project}_{suffix}.mp4"

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", out_labels[0], "-map", out_labels[1],
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg render failed for {orientation}")

    thumb_path = out_dir / f"{project}_{suffix}_thumb.jpg"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(out_path), "-ss", "1", "-vframes", "1", str(thumb_path)]
    )
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("mode", nargs="?", default="both", choices=["both", "v", "h"])
    args = parser.parse_args()

    require_project(args.project)
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg not found on PATH.")

    config = load_config()
    fps = 30
    fontfile = config["video"].get("caption_fontfile")
    outputs = []
    if args.mode in ("both", "v"):
        dims = config["video"]["vertical"]
        outputs.append(render_orientation(args.project, "vertical", dims["width"], dims["height"], fps, fontfile))
    if args.mode in ("both", "h"):
        dims = config["video"]["horizontal"]
        outputs.append(render_orientation(args.project, "horizontal", dims["width"], dims["height"], fps, fontfile))

    for p in outputs:
        print(f"rendered {p}")


if __name__ == "__main__":
    main()
