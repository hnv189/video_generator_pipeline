#!/usr/bin/env python3
"""Download candidate source clips with yt-dlp and record them in sources.json.

Usage:
    # YouTube, by direct URL
    python scripts/download.py <project> --platform youtube --url <url>

    # YouTube, by search query (downloads the top N results)
    python scripts/download.py <project> --platform youtube --query "..." --count 3

    # Douyin — search isn't reliably scriptable; pass pasted URLs
    python scripts/download.py <project> --platform douyin --url <url>
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (  # noqa: E402
    require_project,
    sources_dir,
    sources_manifest_path,
    load_config,
    read_json,
    write_json,
)


def run_yt_dlp(target: str, outdir: Path, max_resolution: str) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    fmt = "bestvideo[height<=2160]+bestaudio/best" if max_resolution == "4k" else \
          "bestvideo[height<=1080]+bestaudio/best"
    out_tmpl = str(outdir / "%(id)s.%(ext)s")

    info_proc = subprocess.run(
        ["yt-dlp", "-J", "--no-playlist", target],
        capture_output=True, text=True,
    )
    if info_proc.returncode != 0:
        raise SystemExit(f"yt-dlp metadata fetch failed for {target}:\n{info_proc.stderr}")
    info = json.loads(info_proc.stdout)

    dl_proc = subprocess.run(
        [
            "yt-dlp", "-f", fmt, "--merge-output-format", "mp4",
            "--no-playlist", "-o", out_tmpl, target,
        ],
    )
    if dl_proc.returncode != 0:
        raise SystemExit(f"yt-dlp download failed for {target}")

    path = outdir / f"{info['id']}.mp4"
    return {
        "id": info.get("id"),
        "title": info.get("title"),
        "duration": info.get("duration"),
        "resolution": f"{info.get('width')}x{info.get('height')}",
        "path": str(path),
        "url": target,
        "selected": True,
    }


def douyin_fallback(target: str, outdir: Path) -> dict:
    """douyin-downloader fallback when yt-dlp can't handle a Douyin URL."""
    if shutil.which("douyin-downloader") is None:
        raise SystemExit(
            "Neither yt-dlp nor douyin-downloader could handle this Douyin URL. "
            "Install douyin-downloader or paste a different link."
        )
    outdir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["douyin-downloader", "-u", target, "-o", str(outdir)])
    if proc.returncode != 0:
        raise SystemExit(f"douyin-downloader failed for {target}")
    raise SystemExit(
        "douyin-downloader ran; add the resulting file to sources.json manually "
        "(id, platform, title, duration, resolution, path) since its metadata format varies."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--platform", required=True, choices=["youtube", "douyin"])
    parser.add_argument("--url")
    parser.add_argument("--query")
    parser.add_argument("--count", type=int, default=3, help="results to fetch for --query")
    args = parser.parse_args()

    require_project(args.project)
    config = load_config()
    outdir = sources_dir(args.project)
    manifest_path = sources_manifest_path(args.project)
    manifest = read_json(manifest_path, [])
    existing_ids = {(e["platform"], e["id"]) for e in manifest}

    targets = []
    if args.url:
        targets.append(args.url)
    elif args.query:
        if args.platform != "youtube":
            raise SystemExit("--query search is only scripted for YouTube; paste Douyin URLs with --url.")
        targets.append(f"ytsearch{args.count}:{args.query}")
    else:
        raise SystemExit("Pass --url or --query")

    max_res = config["video"]["max_resolution"]
    new_entries = []
    for target in targets:
        if args.platform == "youtube":
            entries = _download_youtube(target, outdir, max_res)
        else:
            entries = [douyin_via_ytdlp_or_fallback(target, outdir, max_res)]
        for e in entries:
            e["platform"] = args.platform
            key = (e["platform"], e["id"])
            if key in existing_ids:
                print(f"skip duplicate: {e['platform']}/{e['id']}")
                continue
            existing_ids.add(key)
            manifest.append(e)
            new_entries.append(e)

    write_json(manifest_path, manifest)
    print(f"Added {len(new_entries)} clip(s). Manifest: {manifest_path}")
    for e in new_entries:
        print(f"  [{e['platform']}] {e['id']} — {e['title']} ({e['duration']}s, {e['resolution']})")


def _download_youtube(target: str, outdir: Path, max_res: str):
    """Handles both direct URLs (1 result) and ytsearchN: queries (N results)."""
    fmt = "bestvideo[height<=2160]+bestaudio/best" if max_res == "4k" else \
          "bestvideo[height<=1080]+bestaudio/best"
    out_tmpl = str(outdir / "%(id)s.%(ext)s")
    outdir.mkdir(parents=True, exist_ok=True)

    info_proc = subprocess.run(
        ["yt-dlp", "-J", "--flat-playlist" if target.startswith("ytsearch") else "--no-playlist", target],
        capture_output=True, text=True,
    )
    if info_proc.returncode != 0:
        raise SystemExit(f"yt-dlp metadata fetch failed for {target}:\n{info_proc.stderr}")
    data = json.loads(info_proc.stdout)
    entries_info = data["entries"] if "entries" in data else [data]

    results = []
    for info in entries_info:
        url = info.get("webpage_url") or info.get("url") or info.get("id")
        dl_proc = subprocess.run(
            ["yt-dlp", "-f", fmt, "--merge-output-format", "mp4", "--no-playlist", "-o", out_tmpl, url]
        )
        if dl_proc.returncode != 0:
            print(f"warning: download failed for {url}, skipping")
            continue
        full_info_proc = subprocess.run(["yt-dlp", "-J", "--no-playlist", url], capture_output=True, text=True)
        full_info = json.loads(full_info_proc.stdout) if full_info_proc.returncode == 0 else info
        results.append({
            "id": full_info.get("id"),
            "title": full_info.get("title"),
            "duration": full_info.get("duration"),
            "resolution": f"{full_info.get('width')}x{full_info.get('height')}",
            "path": str(outdir / f"{full_info.get('id')}.mp4"),
            "url": full_info.get("webpage_url", url),
            "selected": True,
        })
    return results


def douyin_via_ytdlp_or_fallback(target: str, outdir: Path, max_res: str) -> dict:
    try:
        return run_yt_dlp(target, outdir, max_res)
    except SystemExit:
        return douyin_fallback(target, outdir)


if __name__ == "__main__":
    main()
