# SPDX-License-Identifier: AGPL-3.0-only
"""Refresh this repository's explicit license inventory after reviewed changes."""
import json
from pathlib import Path
from build_host_package import license_for

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {".git", "dist", "__pycache__", ".venv", "local-trials"}


def main():
    paths = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and not any(x in IGNORED for x in p.relative_to(ROOT).parts)}
    paths.add("license-map.json")
    result = {"schema_version": "1.0", "scope": "Selected files in this new source tree only; preserve upstream notices and exceptions", "files": [{"path": path, **license_for(path)} for path in sorted(paths)]}
    (ROOT / "license-map.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8", newline="\n")
    print(f"Recorded {len(paths)} selected paths; classification is not a rights audit.")


if __name__ == "__main__":
    main()
