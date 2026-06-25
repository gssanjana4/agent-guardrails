# agent-guardrails

A tiny, zero-dependency policy engine for **gating AI-agent actions**.

The moment an AI agent can *act* — send money, delete data, email a customer —
the risk stops being "it said something wrong" and becomes "it *did* something
wrong." `agent-guardrails` is a small layer you put in front of any tool call to
decide whether an action may run on its own, must pause for a human, or should be
blocked outright.

No frameworks. No dependencies. ~120 lines. Drop it in.

## Install

```bash
git clone https://github.com/<you>/agent-guardrails.git
cd agent-guardrails
```

It's pure standard-library Python (3.8+), so there's nothing to install.

## Quick start

```python
from agent_guardrails import Action, GuardrailPolicy

policy = GuardrailPolicy(
    confirm_threshold=1000,                 # impact >= 1000 needs a human
    block_tags=frozenset({"delete_prod"}),  # never allowed, ever
    max_per_minute=5,                       # rate-limit executed actions
)

def human_confirm(action, decision):
    # plug in your own UI / Slack approval / CLI prompt
    return input(f"Approve '{action.name}'? [y/N] ").lower() == "y"

result = policy.run(
    Action("issue $10,000 refund", impact=10000),
    execute=lambda a: refund(a),
    confirm=human_confirm,
)
print(result["status"])  # "executed", "held", or "blocked"
```

## How decisions are made

`policy.evaluate(action)` is pure — it returns a `Decision` (`allow`,
`confirm`, or `block`) without running anything, so it's trivial to test:

1. **Block** if the action carries a tag in `block_tags`.
2. **Block** if the per-minute rate limit is already reached.
3. **Confirm** if `impact >= confirm_threshold` (unless the action has an
   `allow_tags` tag that fast-tracks it).
4. **Allow** otherwise.

`policy.run(action, execute, confirm)` applies the decision: it runs `execute`
for allowed actions, calls `confirm` for ones that need a human (holding the
action if the human declines), and skips blocked actions entirely.

## Example

```bash
python example.py
```

```
tag 5 support tickets        -> executed  (within policy)
issue $10,000 refund         -> held      (impact 10000 >= threshold 1000)
drop production table        -> blocked   (blocked tag(s): delete_prod)
```

## Tests

```bash
python run_tests.py     # zero-dependency runner
# or, if you have it:
pytest
```

```
8/8 passed
```

## Why use it

- **Explicit, auditable rules** instead of hoping the model behaves.
- **Pure decision function** that's easy to unit-test and reason about.
- **Composable**: impact thresholds, allow/deny tags, and rate limits combine.
- **Tiny**: one file, no dependencies, easy to read in a sitting.

## License

MIT — see [LICENSE](LICENSE).
