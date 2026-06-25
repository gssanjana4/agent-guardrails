"""agent_guardrails.policy — a tiny policy engine for gating AI-agent actions.

The idea: once an AI agent can *act* (send money, delete data, email people),
you want a small, explicit layer that decides whether each action may run on
its own, must pause for a human, or should be blocked outright.

No dependencies, no framework. Drop it in front of any tool call.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

# Decision outcomes
ALLOW = "allow"
CONFIRM = "confirm"
BLOCK = "block"


@dataclass(frozen=True)
class Action:
    """A proposed action an agent wants to take.

    impact: a caller-supplied risk/cost score (e.g. dollars, rows affected).
    tags:   free-form labels used by allow/deny rules (e.g. "email", "payment").
    """

    name: str
    impact: float = 0.0
    tags: tuple = ()


@dataclass(frozen=True)
class Decision:
    outcome: str  # ALLOW | CONFIRM | BLOCK
    reason: str


@dataclass
class GuardrailPolicy:
    """Decides what happens to each Action.

    confirm_threshold: impact at/above which an action needs human confirmation.
    block_tags:        any action carrying one of these tags is blocked.
    allow_tags:        actions with one of these tags skip the impact check.
    max_per_minute:    optional rate limit on executed actions.
    """

    confirm_threshold: float = 1000.0
    block_tags: frozenset = frozenset()
    allow_tags: frozenset = frozenset()
    max_per_minute: Optional[int] = None
    _exec_times: list = field(default_factory=list, repr=False)

    def _recent_exec_count(self, now: float) -> int:
        self._exec_times = [t for t in self._exec_times if now - t < 60.0]
        return len(self._exec_times)

    def evaluate(self, action: Action, now: Optional[float] = None) -> Decision:
        """Return a Decision without running anything (pure, easy to test)."""
        now = time.time() if now is None else now
        tags = set(action.tags)

        if tags & self.block_tags:
            bad = ", ".join(sorted(tags & self.block_tags))
            return Decision(BLOCK, f"blocked tag(s): {bad}")

        if self.max_per_minute is not None and self._recent_exec_count(now) >= self.max_per_minute:
            return Decision(BLOCK, f"rate limit reached ({self.max_per_minute}/min)")

        if action.impact >= self.confirm_threshold and not (tags & self.allow_tags):
            return Decision(
                CONFIRM,
                f"impact {action.impact:g} >= threshold {self.confirm_threshold:g}",
            )

        return Decision(ALLOW, "within policy")

    def run(
        self,
        action: Action,
        execute: Callable[[Action], object],
        confirm: Optional[Callable[[Action, Decision], bool]] = None,
        now: Optional[float] = None,
    ) -> dict:
        """Evaluate, then execute / hold / block. Returns a structured result."""
        now = time.time() if now is None else now
        decision = self.evaluate(action, now=now)

        if decision.outcome == BLOCK:
            return {"status": "blocked", "reason": decision.reason, "result": None}

        if decision.outcome == CONFIRM:
            approved = bool(confirm and confirm(action, decision))
            if not approved:
                return {"status": "held", "reason": decision.reason, "result": None}

        self._exec_times.append(now)
        return {"status": "executed", "reason": decision.reason, "result": execute(action)}


def make_audited_confirm(log: list) -> Callable[[Action, Decision], bool]:
    """Helper: a confirm() that records every prompt to `log` and denies by
    default. Swap in your own UI; this is handy for tests and dry runs."""

    def _confirm(action: Action, decision: Decision) -> bool:
        log.append({"action": action.name, "reason": decision.reason})
        return False

    return _confirm
