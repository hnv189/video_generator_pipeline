#!/usr/bin/env python3
"""Scaffold a new video-agent project.

Usage:
    python scripts/new_project.py <slug> "<one-line idea>"
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (  # noqa: E402
    project_dir,
    sources_dir,
    edit_dir,
    exports_dir,
    sources_manifest_path,
    write_json,
    update_pipeline_state,
    slugify,
)

BRIEF_TEMPLATE = """# Brief: {slug}

## Idea
{idea}

## Hook
TODO — the first 2.5s: what stops the scroll.

## Structure
- Hook:
- Setup:
- Payoff:

## Target duration
TODO seconds

## Search queries
### YouTube
1.
2.
3.

### Douyin
1.
2.
3.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("slug")
    parser.add_argument("idea")
    args = parser.parse_args()

    slug = slugify(args.slug)
    root = project_dir(slug)
    if root.exists():
        raise SystemExit(f"Project '{slug}' already exists at {root}")

    sources_dir(slug).mkdir(parents=True)
    edit_dir(slug).mkdir(parents=True)
    exports_dir(slug).mkdir(parents=True)

    brief_path = root / "brief.md"
    brief_path.write_text(
        BRIEF_TEMPLATE.format(slug=slug, idea=args.idea), encoding="utf-8"
    )
    write_json(sources_manifest_path(slug), [])

    update_pipeline_state(slug, "idea", "running", f'Idea: "{args.idea}"')
    print(f"Scaffolded {root}")
    print(f"Next: fill in {brief_path}, then present it for review.")


if __name__ == "__main__":
    main()
