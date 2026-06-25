from agent_guardrails import (
    ALLOW,
    BLOCK,
    CONFIRM,
    Action,
    GuardrailPolicy,
    make_audited_confirm,
)


def test_low_impact_allows():
    p = GuardrailPolicy(confirm_threshold=1000)
    assert p.evaluate(Action("tag 5 tickets", impact=5)).outcome == ALLOW


def test_high_impact_needs_confirm():
    p = GuardrailPolicy(confirm_threshold=1000)
    assert p.evaluate(Action("refund $10k", impact=10000)).outcome == CONFIRM


def test_block_tag_blocks():
    p = GuardrailPolicy(block_tags=frozenset({"delete_prod"}))
    d = p.evaluate(Action("drop table", impact=1, tags=("delete_prod",)))
    assert d.outcome == BLOCK


def test_allow_tag_bypasses_threshold():
    p = GuardrailPolicy(confirm_threshold=1000, allow_tags=frozenset({"trusted"}))
    d = p.evaluate(Action("big but trusted", impact=99999, tags=("trusted",)))
    assert d.outcome == ALLOW


def test_run_executes_low_impact():
    p = GuardrailPolicy(confirm_threshold=1000)
    out = p.run(Action("ping", impact=0), execute=lambda a: "ok")
    assert out["status"] == "executed" and out["result"] == "ok"


def test_run_holds_when_confirm_denied():
    p = GuardrailPolicy(confirm_threshold=10)
    log = []
    out = p.run(
        Action("send money", impact=500),
        execute=lambda a: "SENT",
        confirm=make_audited_confirm(log),
    )
    assert out["status"] == "held"
    assert out["result"] is None
    assert log == [{"action": "send money", "reason": out["reason"]}]


def test_run_executes_when_confirm_approved():
    p = GuardrailPolicy(confirm_threshold=10)
    out = p.run(
        Action("send money", impact=500),
        execute=lambda a: "SENT",
        confirm=lambda a, d: True,
    )
    assert out["status"] == "executed" and out["result"] == "SENT"


def test_rate_limit_blocks_after_n():
    p = GuardrailPolicy(confirm_threshold=10_000, max_per_minute=2)
    t = 1000.0  # fixed clock so the test is deterministic
    assert p.run(Action("a"), execute=lambda a: 1, now=t)["status"] == "executed"
    assert p.run(Action("b"), execute=lambda a: 1, now=t)["status"] == "executed"
    assert p.run(Action("c"), execute=lambda a: 1, now=t)["status"] == "blocked"
    # 61s later the window has cleared
    assert p.run(Action("d"), execute=lambda a: 1, now=t + 61)["status"] == "executed"
