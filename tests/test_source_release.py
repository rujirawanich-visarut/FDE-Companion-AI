# SPDX-License-Identifier: AGPL-3.0-only
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
try:
    from build_source_release import source_archive
finally:
    sys.path.pop(0)


class SourceReleaseTests(unittest.TestCase):
    def test_unlisted_workspace_file_is_not_disclosed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "public.txt").write_text("selected source", encoding="utf-8")
            (root / "private-note.txt").write_text("not selected for release", encoding="utf-8")
            (root / "license-map.json").write_text(json.dumps({"files":[{"path":"public.txt"}]}), encoding="utf-8")
            with zipfile.ZipFile(io.BytesIO(source_archive(root))) as archive:
                self.assertEqual(archive.namelist(), ["fde-companion-ai-harness/public.txt"])

    def test_corresponding_development_source_is_present_without_local_output(self):
        with zipfile.ZipFile(io.BytesIO(source_archive())) as archive:
            names = set(archive.namelist())
            prefix = "fde-companion-ai-harness/"
            for relative in ("HARNESS.md", "LICENSE.md", "tools/build_host_package.py", "tools/build_source_release.py", "tests/test_packaging.py", "skills/polymath-cartographer/scripts/analyze_graph.py", "eval/rubric.md"):
                self.assertIn(prefix + relative, names)
            self.assertFalse(any("/.git/" in p or "/dist/" in p or "/local-trials/" in p or "/__pycache__/" in p for p in names))
            self.assertIsNone(archive.testzip())


if __name__ == "__main__":
    unittest.main()
