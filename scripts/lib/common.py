"""Shared helpers for video-agent pipeline scripts."""
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECTS_DIR = REPO_ROOT / "projects"
PIPELINE_MD = REPO_ROOT / "pipeline.md"
CONFIG_PATH = REPO_ROOT / "config.json"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "project"


def project_dir(slug: str) -> Path:
    return PROJECTS_DIR / slug


def sources_dir(slug: str) -> Path:
    return project_dir(slug) / "sources"


def edit_dir(slug: str) -> Path:
    return project_dir(slug) / "edit"


def exports_dir(slug: str) -> Path:
    return project_dir(slug) / "exports"


def sources_manifest_path(slug: str) -> Path:
    return sources_dir(slug) / "sources.json"


def edl_path(slug: str) -> Path:
    return edit_dir(slug) / "edl.json"


def require_project(slug: str) -> Path:
    p = project_dir(slug)
    if not p.is_dir():
        raise SystemExit(
            f"Project '{slug}' not found under {PROJECTS_DIR}. "
            f"Run: python scripts/new_project.py {slug} \"<idea>\""
        )
    return p


def read_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def update_pipeline_state(slug: str, step: str, status: str, note: str = "") -> None:
    """Upsert a row for `slug` in the pipeline.md status table."""
    text = PIPELINE_MD.read_text(encoding="utf-8") if PIPELINE_MD.exists() else (
        "# Pipeline state\n\n"
        "Steps: `idea` -> `sources` -> `edit` -> `export`\n"
        "Status: `running` | `needs-review` | `approved`\n\n"
        "| Project | Step | Status | Notes |\n"
        "|---|---|---|---|\n\n"
        "## Queue\n\n(empty)\n"
    )
    lines = text.splitlines()
    new_row = f"| {slug} | {step} | {status} | {note} |"
    out = []
    replaced = False
    in_table = False
    for line in lines:
        if line.startswith("| Project"):
            in_table = True
            out.append(line)
            continue
        if in_table and line.startswith("|---"):
            out.append(line)
            continue
        if in_table and line.startswith("|"):
            cols = [c.strip() for c in line.strip("|").split("|")]
            if cols and cols[0] == slug:
                out.append(new_row)
                replaced = True
                continue
            out.append(line)
            continue
        if in_table and line.strip() == "":
            in_table = False
            if not replaced:
                out.append(new_row)
                replaced = True
            out.append(line)
            continue
        out.append(line)
    if in_table and not replaced:
        out.append(new_row)
    PIPELINE_MD.write_text("\n".join(out) + "\n", encoding="utf-8")
