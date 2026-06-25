"""Run: python example.py"""
from agent_guardrails import Action, GuardrailPolicy

policy = GuardrailPolicy(
    confirm_threshold=1000,
    block_tags=frozenset({"delete_prod"}),
    max_per_minute=5,
)

# A human approves nothing here, so only safe actions get through.
deny = lambda action, decision: False

actions = [
    Action("tag 5 support tickets", impact=5),
    Action("issue $10,000 refund", impact=10000),
    Action("drop production table", impact=1, tags=("delete_prod",)),
]

for a in actions:
    out = policy.run(a, execute=lambda x: f"did: {x.name}", confirm=deny)
    print(f"{a.name:28} -> {out['status']:9} ({out['reason']})")
