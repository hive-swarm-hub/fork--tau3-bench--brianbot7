"""Intervention P4-disc — execution discipline, shell-loop cap.

Cap consecutive unproductive shell searches. When the agent has done N
shell calls in a row whose output contained no new _NNNN discoverable
tool name (tracked via state.mentioned_in_kb transitions), drop further
shell calls with a nudge toward escalation or action.

Baseline signal: failing tasks avg 56 shell calls vs 33 on passes
(.agent/learnings.md P4 entry). On brianbot7's lite @ 5059db3 (12/20),
longest-running failed tasks hit 192/200, 142, 133 turns — almost
entirely shell loops against a KB that didn't carry the variant they
needed.

Hypothesis: forcing the LLM out of the shell loop after a threshold
of unproductive greps recovers some tasks (by nudging escalation) and
compresses wall time for the whole concurrent batch.

Status: experimental until Stage-A validates.
"""

from __future__ import annotations

from typing import Optional

from interventions import REGISTRY, HookContext, HookResult, Intervention


THRESHOLD = 20


def execution_discipline(ctx: HookContext) -> Optional[HookResult]:
    tc = ctx.tool_call
    if tc is None or getattr(tc, "name", "") != "shell":
        return None
    count = ctx.state.get("unproductive_shell_count", 0) or 0
    if count < THRESHOLD:
        return None
    return HookResult(
        drop=True,
        drop_note=(
            f"I have run {count} knowledge-base searches without surfacing a new "
            "discoverable tool name ending in _NNNN. Stop searching. Either call "
            "`transfer_to_human_agents` with a `summary` describing what the "
            "customer needs, or — if I already have a viable discoverable variant "
            "in scope — unlock and call it now."
        ),
        log={
            "intervention": "P4-disc",
            "case": "cap_unproductive_shell",
            "count": count,
        },
    )


REGISTRY.register(Intervention(
    id="P4-disc",
    name="execution-discipline-shell-cap",
    hook="gate_pre",
    target_cluster="execution",
    author="brianbot7",
    description=(
        f"Drop consecutive shell calls after {THRESHOLD} unproductive greps "
        "(no new _NNNN discoverable name in output), nudging the LLM to "
        "escalate or act."
    ),
    status="experimental",
    apply=execution_discipline,
))
