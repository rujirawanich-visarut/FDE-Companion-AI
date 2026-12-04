# SPDX-License-Identifier: AGPL-3.0-only
"""Archive selected canonical source, including build/test source, never private output."""
import argparse
import json
from pathlib import Path
from build_host_package import ROOT, checked_file, zip_bytes

IGNORED = {".git", "dist", "__pycache__", ".venv", "local-trials"}


def source_archive(root: Path = ROOT) -> bytes:
    root = root.resolve()
    files = {}
    inventory = json.loads(checked_file(root, "license-map.json").read_text(encoding="utf-8"))
    for item in inventory["files"]:
        relative = item["path"]
        if any(part in IGNORED for part in Path(relative).parts) or Path(relative).name == ".env" or Path(relative).suffix in {".pem", ".key", ".pfx"}:
            raise ValueError(f"Private/generated material in release inventory: {relative}")
        path = checked_file(root, relative)
        files[f"fde-companion-ai-harness/{relative}"] = path.read_bytes()
    return zip_bytes(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.exit(2, "Refusing to overwrite an existing archive.\n")
    if output.is_relative_to(ROOT.resolve()) and not output.is_relative_to(ROOT.resolve() / "dist"):
        parser.exit(2, "Source archive inside repository must be under dist/.\n")
    data = source_archive()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        stream.write(data)
    print(f"Source archive created: {output.name} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
