# SPDX-License-Identifier: AGPL-3.0-only
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run_helper(relative, *args):
    return subprocess.run([sys.executable, "-X", "utf8", "-B", str(ROOT / relative), *map(str, args)], capture_output=True, text=True, encoding="utf-8", timeout=30)


class HelperTests(unittest.TestCase):
    def test_graph_reports_supplied_structure_and_preserves_thai(self):
        result = run_helper("skills/polymath-cartographer/scripts/analyze_graph.py", ROOT / "examples/workflow.json", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["graph"]["nodes"][1]["label"], "ตรวจหลักฐาน")
        observations = output["structural_observations"]
        self.assertEqual(observations["sinks"], ["C"])
        self.assertEqual(observations["intermediate_node_cuts"][0]["node"], "B")

    def test_graph_rejects_dangling_edge(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid.json"
            path.write_text(json.dumps({"schema_version":"1.0.0", "nodes":[{"id":"A"}], "edges":[{"id":"e1","source":"A","target":"MISSING"}]}), encoding="utf-8")
            result = run_helper("skills/polymath-cartographer/scripts/analyze_graph.py", path, "--format", "json")
            self.assertEqual(result.returncode, 2)

    def test_graph_label_is_not_executed(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "unexpected.txt"
            label = f"__import__('pathlib').Path({str(marker)!r}).write_text('executed')"
            path = Path(temp) / "label.json"
            path.write_text(json.dumps({"schema_version":"1.0.0", "nodes":[{"id":"A","label":label}], "edges":[]}), encoding="utf-8")
            result = run_helper("skills/polymath-cartographer/scripts/analyze_graph.py", path, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(marker.exists())
            self.assertEqual(json.loads(result.stdout)["graph"]["nodes"][0]["label"], label)

    def test_csv_computation_and_read_only_source(self):
        with tempfile.TemporaryDirectory() as temp:
            source = ROOT / "examples/intake.csv"
            before = source.read_bytes()
            request, output = Path(temp) / "request.json", Path(temp) / "evidence.json"
            request.write_text(json.dumps({"schema_version":"1.0.0", "operation":"analyze", "file":str(source), "columns":["c3"]}), encoding="utf-8")
            result = run_helper("skills/polymath-data-explorer/scripts/explore_data.py", request, "--output", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            evidence = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(evidence["summaries"][0]["result"]["mean"], 6)
            self.assertEqual(evidence["summaries"][0]["result"]["count"], 3)
            self.assertFalse(evidence["semantic_or_causal_verification"])
            self.assertEqual(source.read_bytes(), before)

    def test_csv_missing_input_does_not_emit_success(self):
        with tempfile.TemporaryDirectory() as temp:
            request, output = Path(temp) / "request.json", Path(temp) / "evidence.json"
            request.write_text(json.dumps({"schema_version":"1.0.0", "operation":"analyze", "file":str(Path(temp)/"absent.csv")}), encoding="utf-8")
            result = run_helper("skills/polymath-data-explorer/scripts/explore_data.py", request, "--output", output)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
