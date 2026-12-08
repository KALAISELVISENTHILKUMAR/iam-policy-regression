import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from audit import audit, compile_policy, decide, matches

ROOT = Path(__file__).resolve().parent


def run(path):
    return subprocess.run([sys.executable, str(ROOT / "audit.py"), str(path)],
                          capture_output=True, text=True, check=False)


class RegressionTests(unittest.TestCase):
    def test_pass_with_intended_change(self):
        p = run(ROOT / "pass.json")
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual((d["case_count"], d["changed_count"], d["failed_count"]), (4, 1, 0))
        self.assertEqual(d["cases"][3]["change"], "access_added")

    def test_regression_is_named(self):
        p = run(ROOT / "regression.json")
        self.assertEqual(p.returncode, 1, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["failed_count"], 1)
        case = next(x for x in d["cases"] if not x["passed"])
        self.assertEqual(case["id"], "other-team-stays-private")
        self.assertEqual(case["after"]["rules"], ["report-reader"])

    def test_explicit_deny_wins_over_allow(self):
        rules = [{"id": k, "effect": k, "actions": ["report:*"], "resources": ["reports:*"]}
                 for k in ("deny", "allow")]
        for order in (rules, rules[::-1]):
            p = compile_policy(order, "rules")
            self.assertEqual(decide(p, "REPORT:read", "reports:archive")["reason"], "explicit_deny")

    def test_resource_matching_is_case_sensitive(self):
        policy = compile_policy([{"id": "case", "effect": "allow", "actions": ["report:*"],
                                  "resources": ["reports:red/*"]}], "rules")
        self.assertEqual(decide(policy, "REPORT:read", "reports:Red/a")["reason"], "implicit_deny")

    def test_concrete_case_cannot_be_pattern(self):
        data = json.loads((ROOT / "pass.json").read_text(encoding="utf-8"))
        data["cases"][0]["resource"] = "reports:*"
        with self.assertRaises(ValueError):
            audit(data)

    def test_repeated_wildcards_have_bounded_matching(self):
        self.assertFalse(matches("*a" * 75 + "z", "a" * 150))
        self.assertTrue(matches("*a" * 75 + "z", "a" * 150 + "z"))

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "dup.json"
            p.write_text('{"baseline":[],"baseline":[]}', encoding="utf-8")
            result = run(p)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate key", result.stderr)


if __name__ == "__main__":
    unittest.main()
