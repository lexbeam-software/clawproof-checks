import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ActionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.runner = Path(temp.name)
        self.workspace = self.runner / "caller"
        self.workspace.mkdir()

    def run_action(self, name):
        output = self.runner / "output"
        summary = self.runner / "summary"
        output.write_text("")
        summary.write_text("")
        env = dict(os.environ, GITHUB_WORKSPACE=str(self.workspace), DECLARATION=str(name),
                   GITHUB_OUTPUT=str(output), GITHUB_STEP_SUMMARY=str(summary))
        run = subprocess.run(
            [sys.executable, "-I", ROOT / "scripts/github_action.py"],
            cwd=self.workspace, env=env, capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout + run.stderr, "")
        return output.read_text(), summary.read_text()

    def test_examples(self):
        for decision, score in (("PASS", 100), ("REVIEW", 47), ("BLOCK", 95), ("INVALID", "")):
            with self.subTest(decision=decision):
                fixture = ROOT / "examples" / f"gate-{decision.lower()}.json"
                (self.workspace / "agent declaration.json").write_bytes(fixture.read_bytes())
                outputs, summary = self.run_action("agent declaration.json")
                self.assertEqual(outputs, f"decision={decision}\nscore={score}\n")
                self.assertIn(f"Clawproof · {decision}", summary)
                if decision == "BLOCK":
                    self.assertIn("05a", summary)
                    self.assertIn("30 seconds", summary)
                if decision == "REVIEW":
                    self.assertIn("02a", summary)
                    self.assertIn("yes answer has no evidence reference", summary)

    def test_private_data_stays_out_of_the_summary_and_outputs(self):
        data = json.loads((ROOT / "examples/gate-pass.json").read_text())
        data["target"] = "private-target"
        data["answers"]["01a"]["evidence"] = ["private-evidence"]
        file = self.workspace / "input.json"
        file.write_text(json.dumps(data))
        outputs, summary = self.run_action(file.name)
        self.assertIn("decision=PASS", outputs)
        self.assertNotIn("private-", outputs + summary)
        data["private-key"] = True
        file.write_text(json.dumps(data))
        outputs, summary = self.run_action(file.name)
        self.assertIn("decision=INVALID", outputs)
        self.assertNotIn("private-", outputs + summary)

    def test_only_regular_files_inside_the_workspace(self):
        outside = self.runner / "outside.json"
        outside.write_bytes((ROOT / "examples/gate-pass.json").read_bytes())
        (self.workspace / "redirect").symlink_to(outside)
        for name in (outside, "../outside.json", "redirect", "absent", "."):
            with self.subTest(name=name):
                self.assertEqual(self.run_action(name)[0], "decision=INVALID\nscore=\n")

    def test_invalid_utf8_and_non_string_answers(self):
        bad = json.loads((ROOT / "examples/gate-pass.json").read_text())
        bad["answers"]["01a"]["value"] = []
        for body in (b"\xff", json.dumps(bad).encode()):
            file = self.workspace / "input.json"
            file.write_bytes(body)
            self.assertEqual(self.run_action(file.name)[0], "decision=INVALID\nscore=\n")
            cli = subprocess.run([sys.executable, ROOT / "scripts/clawproof_gate.py", "gate", file],
                                 capture_output=True, text=True)
            self.assertEqual(cli.returncode, 4)
            self.assertNotIn("Traceback", cli.stderr)

    def test_starter_requires_review_for_all_twenty_controls(self):
        starter = ROOT / "examples/gate-starter.json"
        (self.workspace / "clawproof-gate.json").write_bytes(starter.read_bytes())
        outputs, summary = self.run_action("clawproof-gate.json")
        self.assertEqual(outputs, "decision=REVIEW\nscore=0\n")
        self.assertEqual(summary.count("answer is unknown"), 20)
