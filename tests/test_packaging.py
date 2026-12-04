# SPDX-License-Identifier: AGPL-3.0-only
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("builder", ROOT / "tools/build_host_package.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class PackagingTests(unittest.TestCase):
    def test_native_packages_resolve_actual_catalog_resources(self):
        for host in ("codex", "antigravity"):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / host
                builder.build(host, output)
                catalog = json.loads((output / "catalog.json").read_text(encoding="utf-8"))
                self.assertEqual(len(catalog["skills"]), 7)
                for item in catalog["skills"]:
                    self.assertTrue(item["entrypoint"].startswith(".agents/skills/"))
                    original = ROOT / "skills" / item["id"] / "SKILL.md"
                    self.assertEqual((output / item["entrypoint"]).read_bytes(), original.read_bytes())
                self.assertEqual((output / "HARNESS.md").read_bytes(), (ROOT / "HARNESS.md").read_bytes())
                self.assertTrue((output / "AGENTS.md").exists())
                self.assertEqual((output / "AGENTS.md").read_bytes(), (ROOT / f"adapters/{host}/AGENTS.md").read_bytes())
                self.assertFalse(any(p.name in {"eval", "tests", "tools"} for p in output.iterdir()))

    def test_antigravity_autoload_rules_and_skill_disambiguation(self):
        import re
        try:
            import yaml
        except ModuleNotFoundError:
            yaml = None

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "antigravity"
            builder.build("antigravity", output)

            agents_md = output / "AGENTS.md"
            self.assertTrue(agents_md.is_file())
            self.assertLess(len(agents_md.read_bytes()), builder.ANTIGRAVITY_RULE_LIMIT)

            rules_dir = output / ".agents/rules"
            self.assertTrue(rules_dir.is_dir())
            # Antigravity scans only immediate .md children under .agents/rules/
            entries = sorted(rules_dir.iterdir())
            self.assertTrue(all(p.is_file() and p.suffix == ".md" for p in entries))
            self.assertEqual(
                [p.name for p in entries],
                ["epistemic-contract.md", "fde-working-method.md", "routing-and-handoffs.md"],
            )
            for rule_path in entries:
                raw = rule_path.read_bytes()
                self.assertLess(len(raw), builder.ANTIGRAVITY_RULE_LIMIT)
                text = raw.decode("utf-8")
                self.assertTrue(text.startswith("---\n"), f"Frontmatter must start at byte 0: {rule_path.name}")
                match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
                self.assertIsNotNone(match, f"Missing YAML frontmatter: {rule_path.name}")
                if yaml is not None:
                    meta = yaml.safe_load(match.group(1))
                    self.assertEqual(meta.get("trigger"), "model_decision")
                    self.assertIsInstance(meta.get("description"), str)
                    self.assertTrue(20 <= len(meta["description"]) <= 512)
                else:
                    self.assertIn("trigger: model_decision\n", match.group(1))
                    self.assertRegex(match.group(1), r'description: ".+"')

            skill_files = sorted((output / ".agents/skills").glob("*/SKILL.md"))
            self.assertEqual(len(skill_files), 7)
            for skill_path in skill_files:
                text = skill_path.read_text(encoding="utf-8")
                match = re.match(r"^---\n(.*?)\n---", text, re.S)
                self.assertIsNotNone(match, f"Missing skill frontmatter: {skill_path}")
                if yaml is not None:
                    meta = yaml.safe_load(match.group(1))
                    desc = meta["description"]
                    self.assertLessEqual(len(desc), 512, f"Keep discovery description concise: {meta['name']}")
                    self.assertIn("Not for", desc, f"Expected explicit negative boundary: {meta['name']}")

    def test_copilot_zips_have_root_entrypoint_and_preserved_notice(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "copilot"
            builder.build("copilot", output)
            archives = sorted((output / "skill_zips").glob("*.zip"))
            self.assertEqual(len(archives), 8)
            self.assertLessEqual(len((output / "agent-instructions.txt").read_text(encoding="utf-8")), 8_000)
            for path in archives:
                with self.subTest(package=path.name), zipfile.ZipFile(path) as archive:
                    self.assertIsNone(archive.testzip())
                    self.assertIn("SKILL.md", archive.namelist())
                    self.assertNotIn("eval/rubric.md", archive.namelist())
                    self.assertTrue(all(not n.startswith(("eval/", "tests/", "qa/")) for n in archive.namelist()))
                    self.assertIn("LICENSES/AGPL-3.0-only.txt", archive.namelist())
                    license_inventory = json.loads(archive.read("license-map.json"))
                    self.assertEqual({x["path"] for x in license_inventory["files"]}, set(archive.namelist()))
                    if path.stem == "fde-companion-core":
                        registry = json.loads(archive.read("catalog.json"))
                        self.assertEqual(registry["mode"], "native_inventory")
                        self.assertTrue(all(x["entrypoint"] is None and x["native_skill_name"] == x["id"] for x in registry["skills"]))
                    if path.stem == "polymath-cartographer":
                        self.assertEqual(archive.read("NOTICE.txt"), (ROOT / "skills/polymath-cartographer/NOTICE.txt").read_bytes())

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "existing"
            output.mkdir()
            canary = output / "work.txt"
            canary.write_bytes(b"keep this work")
            with self.assertRaises(FileExistsError):
                builder.build("codex", output)
            self.assertEqual(canary.read_bytes(), b"keep this work")

    def test_source_and_ancestor_outputs_are_rejected(self):
        for output in (ROOT, ROOT.parent, ROOT / "skills/new-output"):
            with self.subTest(path=str(output)), self.assertRaises(ValueError):
                builder.build("codex", output)

    def test_archive_bytes_are_reproducible(self):
        with tempfile.TemporaryDirectory() as temp:
            left, right = Path(temp) / "a", Path(temp) / "b"
            builder.build("copilot", left)
            builder.build("copilot", right)
            self.assertEqual((left / "PACKAGE_MANIFEST.json").read_bytes(), (right / "PACKAGE_MANIFEST.json").read_bytes())
            for path in (left / "skill_zips").glob("*.zip"):
                self.assertEqual(path.read_bytes(), (right / "skill_zips" / path.name).read_bytes())

    def test_manifest_matches_actual_emitted_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "native"
            builder.build("codex", output)
            manifest = json.loads((output / "PACKAGE_MANIFEST.json").read_text(encoding="utf-8"))
            mapping = json.loads((output / "license-map.json").read_text(encoding="utf-8"))
            self.assertEqual({x["path"] for x in mapping["files"]}, {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()})
            for item in manifest["files"]:
                data = (output / item["path"]).read_bytes()
                self.assertEqual(len(data), item["bytes"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"])
            self.assertEqual(manifest["status"], "BUILT_LOCALLY_HOST_TRIAL_NOT_RUN")

    def test_archive_path_traversal_is_rejected(self):
        with self.assertRaises(ValueError):
            builder.zip_bytes({"../escape.txt": b"no"})


if __name__ == "__main__":
    unittest.main()
