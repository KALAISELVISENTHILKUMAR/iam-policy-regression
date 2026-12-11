# IAM Policy Regression

A local and GitHub-hosted access-policy regression gate. Compare intended access in a baseline and proposed policy, verify explicitly supplied access cases, and report changed decisions with the matching rule IDs. All examples use **MiniIAM v1**, a fictitious model, and never access a real cloud account.

## Run in GitHub Actions

The workflow runs on pushes to trusted `main` and can be dispatched with `main` selected. [Verified hosted run](https://github.com/KALAISELVISENTHILKUMAR/iam-policy-regression/actions/runs/48715938671) passed the Python suites, allowed the four reviewed cases, and detected a deliberate policy regression in a synthetic fixture. Read the run’s job summary for the check results and input digests.

To validate your own fictional, normalized rule array, add `ci-input/candidate.json` (maximum 512 KiB) on a reviewed main change or in your authorized fork. This repository is public: never commit raw IAM policies, credentials, account IDs, or private resource identifiers. The runner reads only candidate rules from that file, not expectations. It evaluates against `pass.json`’s baseline and cases and fails on malformed data or unexpected decisions. Review changes to the fixtures and workflow separately from candidate edits; the reported digest identifies the inputs but does not certify reviewer approval.

Local equivalent: `python3 ci_verify.py` on Linux. This is an on-push check, not continuous cloud monitoring.

## Setup and demo

Requires Python 3.10+ and no packages or credentials. Clone or download this repo and open a terminal in its root. On Windows, use `py -3` if `python3` is unavailable.

```bash
python3 audit.py pass.json
python3 audit.py regression.json
python3 -m unittest discover -v
```

The first suite has four cases and one intended access change. It exits **0**. The second includes an additional, unintended access change across synthetic teams and exits **1**. Both return a JSON report to stdout. Invalid/missing input exits **2** with an error on stderr.

## MiniIAM v1

A suite has `baseline`, `candidate` and `cases` arrays. Policies are identity-bound lists; each statement has a unique `id`, `effect` (`allow` or `deny`), and nonempty `actions` and `resources` lists. `*` is the only wildcard. Action matching ignores case; resource matching preserves case. A matching explicit deny wins over all allows; if no rule allows the request, it is implicitly denied. Rule ordering does not change decisions.

A case has a unique `id`, concrete `action` and `resource`, and an `expected` candidate decision. Intentional changes pass when the candidate decision matches `expected`. The baseline is used only for change comparison. Pin the cases as an independent, reviewed contract; otherwise changing an expectation can hide a regression.

## Limits and next step

Tests only the supplied cases. It neither models AWS IAM nor analyses conditions, roles, sessions, org boundaries, policy simulation APIs, or transitive permissions. It does not enumerate or recommend escalation paths. Try adding a negative case for a new resource namespace and explain why default denial should remain in effect.

Status: AI-assisted portfolio starter; verified locally and in GitHub Actions, not a production policy engine.

## Local continuous intake

Put the reviewed baseline and access-case expectations in `inbox/reviewed.json` using the `pass.json` schema. Put only the candidate rule array in `inbox/rules.json`. Start `python3 stream.py --inbox inbox`, then send `{"candidate":"rules.json"}`. Update the candidate file from your local policy-review pipeline and submit it again. The startup baseline/expectations stay fixed across events; responses include their SHA-256 alongside the candidate input digest. The original batch commands still apply. Discuss why allowing each candidate to bring its own expected decisions would hide regressions. MiniIAM is not your cloud's policy engine; nothing is connected or applied.

Each JSON line gets a flushed reply before EOF. Check `accepted` for input errors; it does not mean the substantive result was a pass. For the inbox, use a trusted local directory. Input is limited and only flat, regular filenames are allowed; symlink endpoints are rejected. This is a local Linux process, not a deployed/watch service. The batch CLI is unchanged.
