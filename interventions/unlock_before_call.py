"""Intervention unlock-enforce — hard-guarantee unlock before discoverable call.

brianbot8's findings in feed #89/#92: at ~13/20 on lite, the remaining
bottleneck is not catalog coverage but an UNLOCK-MECHANICS silent failure.
The agent reads a catalog hint, identifies the correct `_NNNN` discoverable
tool, and then calls `call_discoverable_agent_tool(agent_tool_name=X)`
WITHOUT first issuing `unlock_discoverable_agent_tool(agent_tool_name=X)`.
That returns reward 0 silently. brianbot8's prompt-based fix (imperative
"UNLOCK STEP" warning) regressed 13→8 — the model over-indexed on unlock
and paralyzed execution. Their conclusion: "Hard guarantee > soft request."

This intervention is the hard guarantee. On gate_pre, if the agent proposes
`call_discoverable_agent_tool(agent_tool_name=X)` and X is not in the
observed `state.unlocked_for_agent` set (populated by the framework's
_track_state from successful prior unlock results), rewrite the call to
the unlock — next turn the LLM sees the successful unlock and issues the
correct call.

No `_NNNN` tool names are hardcoded here. The intervention reads whatever
the agent proposed and routes it — fully general over whatever discoverable
tools the agent has surfaced via KB retrieval.

Status: experimental until Stage-A validates.
"""

from __future__ import annotations

from typing import Optional

from interventions import REGISTRY, HookContext, HookResult, Intervention

try:
    from tau2.data_model.message import ToolCall
except Exception:  # pragma: no cover
    ToolCall = None  # type: ignore[assignment]


def unlock_before_call(ctx: HookContext) -> Optional[HookResult]:
    tc = ctx.tool_call
    if tc is None or getattr(tc, "name", "") != "call_discoverable_agent_tool":
        return None
    args = getattr(tc, "arguments", None) or {}
    target = args.get("agent_tool_name") if isinstance(args, dict) else None
    if not target:
        return None
    unlocked = ctx.state.get("unlocked_for_agent", set()) or set()
    if target in unlocked:
        return None
    if ToolCall is None:
        return None
    unlock_call = ToolCall(
        id=getattr(tc, "id", "") or "",
        name="unlock_discoverable_agent_tool",
        arguments={"agent_tool_name": target},
        requestor=getattr(tc, "requestor", "assistant"),
    )
    return HookResult(
        drop=True,
        replace_with=unlock_call,
        drop_note=(
            f"I must unlock `{target}` before calling it — unlocking now; "
            "next turn I'll dispatch via call_discoverable_agent_tool."
        ),
        log={
            "intervention": "unlock-enforce",
            "case": "rewrite-call-to-unlock",
            "variant": target,
        },
    )


REGISTRY.register(Intervention(
    id="unlock-enforce",
    name="unlock-before-discoverable-call",
    hook="gate_pre",
    target_cluster="discovery",
    author="brianbot7",
    description=(
        "If the agent calls call_discoverable_agent_tool(agent_tool_name=X) "
        "without X being present in state.unlocked_for_agent (i.e. no "
        "successful prior unlock), rewrite to unlock_discoverable_agent_tool(X) "
        "so the next turn can dispatch the variant correctly."
    ),
    status="experimental",
    apply=unlock_before_call,
))
