"""CI entry point for the repository's reviewed fictional policy contract."""
import json
import os
from pathlib import Path
import tempfile

from stream import initialize, parse, process


def main():
    with tempfile.TemporaryDirectory() as name:
        inbox = Path(name)
        reviewed = Path("pass.json").read_bytes()
        (inbox / "reviewed.json").write_bytes(reviewed)
        fixed = initialize(None, inbox)

        def evaluate(rules):
            (inbox / "rules.json").write_bytes(rules)
            return process(inbox, {"candidate": "rules.json"}, fixed)

        passing = evaluate(json.dumps(parse(reviewed)["candidate"]).encode())
        regression = parse(Path("regression.json").read_bytes())
        blocked = evaluate(json.dumps(regression["candidate"]).encode())
        failed = [x for x in blocked["report"]["cases"] if not x["passed"]]
        if (not passing["passed"] or passing["report"]["case_count"] != 4
                or blocked["passed"] or len(failed) != 1
                or failed[0]["id"] != "other-team-stays-private"
                or failed[0]["change"] != "access_added"
                or passing["reviewed_suite_sha256"] != blocked["reviewed_suite_sha256"]):
            raise SystemExit("Fixture control mismatch")

        rows = ["# MiniIAM policy regression", "",
                "- Reviewed fixture: four cases passed.",
                "- Negative control: unexpected cross-team access was blocked.",
                "- Scope: normalized MiniIAM input only; no AWS access or policy deployment."]
        optional = Path("ci-input/candidate.json")
        code = 0
        if optional.is_symlink() or optional.parent.is_symlink() or optional.exists():
            try:
                if optional.is_symlink() or optional.parent.is_symlink() or not optional.is_file():
                    raise ValueError("must be a regular file")
                with optional.open("rb") as reader:
                    candidate = reader.read(524289)
                if len(candidate) > 524288:
                    raise ValueError("input too large")
                result = evaluate(candidate)
                rows += ["- Repository candidate: "
                         + str(result["report"]["failed_count"]) + " failed case(s).",
                         "- Candidate SHA-256: `" + result["candidate_sha256"] + "`."]
                code = int(not result["passed"])
            except (OSError, ValueError, RecursionError, TypeError, OverflowError):
                rows.append("- Repository candidate: rejected invalid input.")
                code = 2

        rows.append("- Reviewed fixture SHA-256: `" + passing["reviewed_suite_sha256"] + "`.")
        summary = "\n".join(rows) + "\n"
        print(summary)
        if destination := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(destination, "a", encoding="utf-8") as output:
                output.write(summary)
        return code


if __name__ == "__main__":
    raise SystemExit(main())
