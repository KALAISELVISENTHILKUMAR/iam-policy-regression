# IAM Policy Regression

An offline access-policy regression gate. Compare intended access in a baseline and proposed policy, verify explicitly supplied access cases, and report changed decisions with the matching rule IDs. All examples use **MiniIAM v1**, a fictitious model, and never access a real cloud account.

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

Status: AI-assisted portfolio starter; verified locally, not a production policy engine.

## Local continuous intake

Put the reviewed baseline and access-case expectations in `inbox/reviewed.json` using the `pass.json` schema. Put only the candidate rule array in `inbox/rules.json`. Start `python3 stream.py --inbox inbox`, then send `{"candidate":"rules.json"}`. Update the candidate file from your local policy-review pipeline and submit it again. The startup baseline/expectations stay fixed across events; responses include their SHA-256 alongside the candidate input digest. The original batch commands still apply. Discuss why allowing each candidate to bring its own expected decisions would hide regressions. MiniIAM is not your cloud's policy engine; nothing is connected or applied.

Each JSON line gets a flushed reply before EOF. Check `accepted` for input errors; it does not mean the substantive result was a pass. For the inbox, use a trusted local directory. Input is limited and only flat, regular filenames are allowed; symlink endpoints are rejected. This is a local Linux process, not a deployed/watch service. The batch CLI is unchanged.
