# SPDX-License-Identifier: AGPL-3.0-only
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("checker", ROOT / "tools/validate.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class MarkdownLinkTests(unittest.TestCase):
    def test_literal_examples_are_not_resource_dependencies(self):
        text = "Use `[label](URL)` as literal syntax.\n```markdown\n[example](not-a-file)\n```\n[real](core/epistemic-contract.md)\n"
        self.assertEqual(list(checker.local_targets(text)), ["core/epistemic-contract.md"])

    def test_real_local_link_is_not_hidden_by_a_remote_link(self):
        text = "[remote](https://example.invalid) and [missing](missing.md#part)"
        self.assertEqual(list(checker.local_targets(text)), ["missing.md"])

    def test_private_anchor_pattern_supports_optional_env_entries(self):
        default_rx = checker.private_anchor_pattern("")
        sample_local = "C:" + "\\" + "Users" + "\\" + "demo" + "\\" + "file.txt"
        sample_cloud = "https://example.sharepoint" + ".com/personal/demo"
        self.assertIsNotNone(default_rx.search(sample_local))
        self.assertIsNotNone(default_rx.search(sample_cloud))
        self.assertIsNone(default_rx.search("acme-internal-anchor"))

        custom_rx = checker.private_anchor_pattern("acme-internal-anchor, corp.local")
        self.assertIsNotNone(custom_rx.search("found ACME-INTERNAL-ANCHOR in draft"))
        self.assertIsNotNone(custom_rx.search("https://corp.local/wiki"))


if __name__ == "__main__":
    unittest.main()
