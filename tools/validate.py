# SPDX-License-Identifier: AGPL-3.0-only
"""Check source artifacts, not agent semantics or external permission enforcement."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote

import yaml

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {".git", "dist", "__pycache__", ".venv", "local-trials"}
BASE_PRIVATE_ANCHOR_PATTERNS = (
    r"[A-Za-z]:[\\/](?:Users|My Drive)",
    r"sharepoint\.com/personal/",
)


def private_anchor_pattern(extra_env: str | None = None) -> re.Pattern[str]:
    """Build generic workstation/cloud anchor pattern plus optional env-supplied private literals."""
    raw = os.environ.get("FDE_PRIVATE_ANCHOR_PATTERNS", "") if extra_env is None else extra_env
    extras = [re.escape(part.strip()) for part in re.split(r"[,\n]+", raw) if part.strip()]
    return re.compile("|".join((*BASE_PRIVATE_ANCHOR_PATTERNS, *extras)), re.I)


def local_targets(text: str):
    """Inspect active Markdown links, leaving fenced/inline code examples alone."""
    visible = []
    fence = None
    length = 0
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if marker:
            if fence is None:
                fence, length = marker.group(1)[0], len(marker.group(1))
            elif marker.group(1)[0] == fence and len(marker.group(1)) >= length and not marker.group(2).strip():
                fence = None
            continue
        if fence is None:
            visible.append(line)
    prose = re.sub(r"(`+).*?\1", "", "\n".join(visible))
    for match in re.finditer(r"\[[^\]\n]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", prose):
        target = unquote(match.group(1).strip("<>"))
        if target.startswith(("http:", "https:", "mailto:", "#")):
            continue
        target = target.split("#", 1)[0]
        if target:
            yield target


def source_files(root: Path):
    return sorted(p for p in root.rglob("*") if p.is_file() and not any(part in IGNORED for part in p.relative_to(root).parts))


def validate(root: Path = ROOT) -> dict:
    root = root.resolve()
    failures = []
    links = 0
    files = source_files(root)
    anchor_rx = private_anchor_pattern()
    for path in files:
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            failures.append(f"Escaping/symlink source: {relative}")
            continue
        data = path.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            failures.append(f"Non-UTF8 source: {relative}")
            continue
        if path.suffix == ".py":
            try:
                ast.parse(text, filename=relative)
            except SyntaxError as error:
                failures.append(f"Python syntax {relative}: {error}")
        if path.suffix == ".md":
            for target in local_targets(text):
                resolved = (path.parent / target).resolve()
                links += 1
                if not resolved.is_relative_to(root) or not resolved.exists():
                    failures.append(f"Broken/external local link: {relative} -> {target}")
        # Exclude this checker itself: its rejection patterns are not source dependencies.
        if relative != "tools/validate.py" and anchor_rx.search(text):
            failures.append(f"Private workstation/enterprise anchor: {relative}")
    catalog = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    names = set()
    for item in catalog["skills"]:
        entry = root / item["entrypoint"]
        if not entry.is_file() or not entry.resolve().is_relative_to(root):
            failures.append(f"Missing skill: {item['id']}")
            continue
        text = entry.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---", text, re.S)
        try:
            meta = yaml.safe_load(match.group(1)) if match else None
            if not isinstance(meta, dict) or meta.get("name") != item["id"] or not isinstance(meta.get("description"), str):
                raise ValueError("name/description mismatch")
            if len(meta["description"]) > 1024 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", meta["name"]):
                raise ValueError("discovery metadata invalid")
            if meta["name"] in names:
                raise ValueError("duplicate skill identity")
            names.add(meta["name"])
        except (ValueError, yaml.YAMLError, AttributeError) as error:
            failures.append(f"Skill metadata {item['id']}: {error}")
    mapping = json.loads((root / "license-map.json").read_text(encoding="utf-8"))
    mapped = {item["path"] for item in mapping["files"]}
    actual = {p.relative_to(root).as_posix() for p in files}
    if mapped != actual:
        failures.append(f"License inventory differs: missing={sorted(actual-mapped)}, stale={sorted(mapped-actual)}")
    provenance = json.loads((root / "docs/BASELINE_PROVENANCE.json").read_text(encoding="utf-8"))
    for item in provenance["files"]:
        path = root / item["path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != item["imported_sha256"]:
            failures.append(f"Imported source drift without provenance update: {item['path']}")
    return {"status": "FAIL" if failures else "PASS", "scope": "Local source/metadata/links/inventory only; not host behavior", "files": len(files), "skills": len(names), "local_links_checked": links, "failures": failures}


def main() -> int:
    try:
        result = validate()
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"status": "FAIL", "error": str(error)}))
        return 1
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
