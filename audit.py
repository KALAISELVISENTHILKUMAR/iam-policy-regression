"""Offline regression tests for the documented synthetic MiniIAM v1 model."""
import argparse
import json
from pathlib import Path
import re
import sys

ACTIONS = re.compile(r"[a-zA-Z0-9*:_-]+", re.ASCII)
RESOURCES = re.compile(r"[a-zA-Z0-9*:/_.-]+", re.ASCII)


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key: {key}")
        out[key] = value
    return out


def assert_keys(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{label}: expected fields {', '.join(keys)}")


def tokens(values, grammar, label):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{label}: expected nonempty pattern list")
    patterns = []
    for value in values:
        if not isinstance(value, str) or len(value) > 160 or not grammar.fullmatch(value):
            raise ValueError(f"{label}: invalid pattern")
        patterns.append(value.lower() if grammar is ACTIONS else value)
    return patterns


def compile_policy(value, label):
    if not isinstance(value, list):
        raise ValueError(f"{label}: policy must be an array of statements")
    result, ids = [], set()
    for rule in value:
        assert_keys(rule, ("id", "effect", "actions", "resources"), label)
        rid, effect = rule["id"], rule["effect"]
        if not isinstance(rid, str) or not rid.strip() or rid in ids or effect not in ("allow", "deny"):
            raise ValueError(f"{label}: invalid rule id/effect")
        ids.add(rid)
        result.append((rid, effect, tokens(rule["actions"], ACTIONS, label),
                       tokens(rule["resources"], RESOURCES, label)))
    return result


def matches(pattern, value):
    # Bounded wildcard matching without regular-expression backtracking.
    previous = [True] + [False] * len(value)
    for character in pattern:
        current = [previous[0] and character == "*"] + [False] * len(value)
        for index, actual in enumerate(value, 1):
            current[index] = (current[index - 1] or previous[index]) if character == "*" else (
                previous[index - 1] and character == actual
            )
        previous = current
    return previous[-1]


def decide(rules, action, resource):
    allowed, denied = [], []
    for rid, effect, actions, resources in rules:
        if any(matches(p, action.lower()) for p in actions) and any(matches(p, resource) for p in resources):
            (allowed if effect == "allow" else denied).append(rid)
    if denied:
        return {"decision": "deny", "reason": "explicit_deny", "rules": sorted(denied)}
    if allowed:
        return {"decision": "allow", "reason": "matching_allow", "rules": sorted(allowed)}
    return {"decision": "deny", "reason": "implicit_deny", "rules": []}


def audit(document):
    assert_keys(document, ("baseline", "candidate", "cases"), "suite")
    old = compile_policy(document["baseline"], "baseline")
    new = compile_policy(document["candidate"], "candidate")
    cases = document["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases: expected a nonempty array")
    results, ids = [], set()
    for case in cases:
        assert_keys(case, ("id", "action", "resource", "expected"), "case")
        cid = case["id"]
        if not isinstance(cid, str) or not cid.strip() or cid in ids:
            raise ValueError("case id must be unique and nonempty")
        ids.add(cid)
        action, resource, expected = case["action"], case["resource"], case["expected"]
        for value, grammar in ((action, ACTIONS), (resource, RESOURCES)):
            if not isinstance(value, str) or "*" in value or len(value) > 160 or not grammar.fullmatch(value):
                raise ValueError(f"{cid}: case action/resource must be a concrete token")
        if expected not in ("allow", "deny"):
            raise ValueError(f"{cid}: expected must be allow or deny")
        before, after = decide(old, action, resource), decide(new, action, resource)
        change = "unchanged"
        if before["decision"] != after["decision"]:
            change = "access_added" if after["decision"] == "allow" else "access_removed"
        results.append({"id": cid, "before": before, "after": after, "change": change,
                        "expected": expected, "passed": after["decision"] == expected})
    return {"case_count": len(results), "changed_count": sum(c["change"] != "unchanged" for c in results),
            "failed_count": sum(not c["passed"] for c in results), "cases": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    args = parser.parse_args()
    try:
        report = audit(json.loads(args.suite.read_text(encoding="utf-8"), object_pairs_hook=unique))
    except (OSError, ValueError) as error:
        print(f"Invalid suite: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(report["failed_count"] > 0)


if __name__ == "__main__":
    sys.exit(main())
