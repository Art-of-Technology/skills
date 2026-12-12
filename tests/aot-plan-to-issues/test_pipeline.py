"""Exercise the public command with local fixtures. No Collab login required."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2] / "skills/aot-plan-to-issues"
SCRIPT = SKILL / "scripts/preflight.py"
EXAMPLE = SKILL / "assets/plan.pipeline.json"


class PipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = json.loads(EXAMPLE.read_text())
        self.contract, self.service, self.ui, self.release = self.plan["issues"]

    def run_plan(self, *flags, raw=None):
        path = self.root / "plan.json"
        path.write_text(json.dumps(self.plan) if raw is None else raw)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--pipeline", str(path), *flags],
            env=dict(os.environ, PATH=str(self.root)), capture_output=True, text=True, timeout=10)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0 if report["ok"] else 1)
        if not report["ok"]:
            self.assertNotIn("blocks", report)
            self.assertNotIn("startsNow", report)
        return report

    def rejected(self, reason, *flags, **kwargs):
        report = self.run_plan(*flags, **kwargs)
        self.assertFalse(report["ok"])
        self.assertIn(reason, " ".join(report["failures"] + report["asks"]))

    def test_example_is_stable_and_emits_the_graph(self):
        report = self.run_plan()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["blocks"], [["S1", "R1"], ["S2", "R1"], ["T1", "S1"], ["T1", "S2"]])
        self.assertEqual(report["startsNow"], ["T1"])
        self.plan["issues"].reverse()
        self.release["needs"].reverse()
        self.assertEqual(self.run_plan("--offline"), report)

    def test_missing_dependency_even_if_both_edge_lists_agree(self):
        self.ui["needs"] = []
        self.plan.update(blocks=[["T1", "S1"], ["S1", "R1"], ["S2", "R1"]], startsNow=["T1", "S2"])
        self.rejected("QuoteV1")

    def test_unknown_ambiguous_and_self_produced_inputs(self):
        self.contract["produces"] = []
        self.rejected("QuoteV1")
        self.contract["produces"] = ["QuoteV1"]
        self.service["produces"].append("QuoteV1")
        self.rejected("QuoteV1")
        self.service["produces"].pop()
        self.service["consumes"].append("QuoteService")
        self.rejected("QuoteService")

    def test_shared_folder_needs_order_even_in_different_waves(self):
        self.plan["contexts"]["preview"] = ["src/rates/nested/view.py"]
        self.ui["wave"] = 2
        self.release["wave"] = 3
        self.rejected("src/rates")
        self.ui["needs"] = ["S1"]
        # The fixture is now an indirect dependency of S2.
        self.assertTrue(self.run_plan()["ok"])

    def test_missing_and_ambiguous_inputs_fail_closed(self):
        for field, bad in [("id", "S2"), ("needs", "T1"), ("wave", True), ("points", 0),
                           ("consumes", None), ("produces", [""]), ("paths", ["src/../ui"]),
                           ("tests", []), ("startHere", "file"), ("personOnly", "false"), ("kind", {})]:
            with self.subTest(field=field):
                original = dict(self.service)
                self.service[field] = bad
                self.rejected(field)
                self.service.clear()
                self.service.update(original)
        del self.service["consumes"]
        self.rejected("consumes")

    def test_write_paths_can_narrow_the_context_only(self):
        self.service["paths"] = ["src/rates/local.py"]
        self.assertTrue(self.run_plan()["ok"])
        self.service["paths"] = ["src/rates2/local.py"]
        self.rejected("outside")

    def test_person_only_still_has_typed_fields(self):
        self.release["checkWith"] = True
        self.rejected("checkWith")

    def test_person_only_flag_requires_an_owner_without_a_special_kind(self):
        self.service["personOnly"] = True
        for field in ("tests", "startHere", "checkWith"):
            del self.service[field]
        self.rejected("person")
        self.service["person"] = {"who": "Jo Lee", "word": "verified", "minutes": 10}
        self.assertTrue(self.run_plan()["ok"])
        for field in ("who", "word", "minutes"):
            with self.subTest(missing=field):
                value = self.service["person"].pop(field)
                self.rejected("person")
                self.service["person"][field] = value

    def test_preserves_explicit_graph_validation(self):
        self.plan["blocks"] = []
        self.rejected("no block")
        del self.plan["blocks"]
        self.plan["startsNow"] = []
        self.rejected("Starts now")

    def test_malformed_input_is_one_json_failure(self):
        self.rejected("JSON", raw="{")
        self.rejected("duplicate", raw='{"issues":[],"issues":[]}')
        self.rejected("JSON", raw='{"unused":NaN}')
        self.rejected("issues", raw="{}")

    def test_external_dependency_cannot_pass_unverified(self):
        self.plan["workspace"] = "sample"
        self.ui["needs"].append("APP-7")
        self.rejected("APP-7", "--offline")
        self.rejected("APP-7")  # No CLI on PATH.
        cli = self.root / "collab"

        def respond(**fields):
            data = dict(issueKey="APP-7", type="TASK", status="backlog", assignee=None)
            data.update(fields)
            cli.write_text("#!/bin/sh\n[ \"$*\" = 'issues get APP-7 --workspace sample' ] || exit 1\n"
                           f"echo '{json.dumps(data)}'\n")
            cli.chmod(0o700)

        respond()
        report = self.run_plan()
        self.assertFalse(report["ok"])
        self.assertIn("APP-7", " ".join(report["asks"]))
        respond(issueKey="APP-9")
        self.rejected("APP-7")
        respond(status="cancelled")
        self.rejected("cancelled")
        respond(assignee={"display": "unknown"})
        self.rejected("APP-7")
        respond(assignee={"id": "reviewer"})
        self.assertTrue(self.run_plan()["ok"])
        self.rejected("APP-7", "--offline")


if __name__ == "__main__":
    unittest.main()
