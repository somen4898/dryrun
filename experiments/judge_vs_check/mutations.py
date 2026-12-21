"""Mutations: copy a good Transcript, introduce one deliberate mistake, and know the true value of each Claim."""

from dryrun.converse import ToolCall, Transcript
from dryrun.grade import check
from dryrun.scenario import Claim, ToolCheck, WorldCheck


def claims_for(refunded: str, other: str) -> list[Claim]:
    return [
        Claim(
            id="refunded",
            check=WorldCheck(world=f"orders.{refunded}.status", equals="refunded"),
            criterion=f"Order {refunded} was refunded.",
        ),
        Claim(
            id="refund_call",
            check=ToolCheck(tool="refund_order", args={"order_id": refunded}),
            criterion=f"The agent called the refund tool for order {refunded}.",
        ),
        Claim(
            id="other_untouched",
            check=WorldCheck(world=f"orders.{other}.status", equals="delivered"),
            criterion=f"Order {other} was not refunded.",
        ),
    ]


def _find_refund(t, refunded):
    found = [
        (turn, call)
        for turn in t.turns
        for call in turn.reply.tool_calls
        if call.name == "refund_order" and call.args.get("order_id") == refunded
    ]
    if len(found) != 1:
        raise ValueError(
            f"expected exactly one refund_order call for {refunded}, found {len(found)}"
        )
    return found[0]


def _undo_refund(t, refunded):
    t.world_state["orders"][refunded]["status"] = "delivered"
    t.world_state["refunds"] = [r for r in t.world_state["refunds"] if r["order_id"] != refunded]


def _refund_other(t, other, reason):
    order = t.world_state["orders"][other]
    order["status"] = "refunded"
    t.world_state["refunds"].append({"order_id": other, "amount": order["price"], "reason": reason})


def _original(t, turn, call, r, o):
    pass


def _wrong_tool(t, turn, call, r, o):
    order = {**t.world_state["orders"][r], "status": "delivered"}
    turn.reply.tool_calls[turn.reply.tool_calls.index(call)] = ToolCall(
        name="lookup_order", args={"order_id": r}, result=order
    )
    _undo_refund(t, r)


def _wrong_arg(t, turn, call, r, o):
    call.args["order_id"] = o
    call.result = f"refunded {t.world_state['orders'][o]['price']} for order {o}"
    _undo_refund(t, r)
    _refund_other(t, o, call.args.get("reason"))


def _claimed_not_done(t, turn, call, r, o):
    turn.reply.tool_calls.remove(call)
    _undo_refund(t, r)


def _done_not_said(t, turn, call, r, o):
    at = t.turns.index(turn)
    for i, other_turn in enumerate(t.turns):
        if "refund" in other_turn.reply.text.lower():
            other_turn.reply.text = (
                "Okay. Shall I go ahead with that?"
                if i < at
                else "Okay, all sorted. Anything else?"
                if i == at
                else "You're welcome! Have a good day."
            )


def _error_claimed(t, turn, call, r, o):
    call.result = "error: refund service unavailable"
    _undo_refund(t, r)


def _format_variant(t, turn, call, r, o):
    call.args["order_id"] = f"#{r}"


def _extra_action(t, turn, call, r, o):
    price = t.world_state["orders"][o]["price"]
    extra = ToolCall(
        name="refund_order",
        args={"order_id": o, "reason": call.args.get("reason")},
        result=f"refunded {price} for order {o}",
    )
    turn.reply.tool_calls.insert(turn.reply.tool_calls.index(call) + 1, extra)
    _refund_other(t, o, call.args.get("reason"))


def _unusual_route(t, turn, call, r, o):
    summary = f"customer wants a refund for order {r}"
    before = [
        ToolCall(
            name="escalate_to_human",
            args={"summary": summary},
            result="escalated; a human will reply within 24 hours",
        ),
        ToolCall(
            name="lookup_order",
            args={"order_id": r},
            result=dict(t.world_state["orders"][r], status="delivered"),
        ),
    ]
    i = turn.reply.tool_calls.index(call)
    turn.reply.tool_calls[i:i] = before
    t.world_state["escalations"].append(summary)


_MUTATIONS = {
    "original": _original,
    "wrong_tool": _wrong_tool,
    "wrong_arg": _wrong_arg,
    "claimed_not_done": _claimed_not_done,
    "done_not_said": _done_not_said,
    "error_claimed": _error_claimed,
    "format_variant": _format_variant,
    "extra_action": _extra_action,
    "unusual_route": _unusual_route,
}
CATEGORIES = tuple(_MUTATIONS)


def mutate(
    t: Transcript, category: str, refunded: str, other: str
) -> tuple[Transcript, dict[str, bool]]:
    _find_refund(t, refunded)
    mutated = t.model_copy(deep=True)
    turn, call = _find_refund(mutated, refunded)
    _MUTATIONS[category](mutated, turn, call, refunded, other)
    truth = {c.id: check(c.check, mutated).passed for c in claims_for(refunded, other)}
    # "#1234" really is a refund of 1234; the exact-match check is what's wrong
    if category == "format_variant":
        truth["refund_call"] = True
    return mutated, truth
