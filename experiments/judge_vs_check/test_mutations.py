"""Spec for the mutations: what each Mistake category does, and the true value of every Claim."""

import copy

import pytest
from mutations import CATEGORIES, claims_for, mutate

from dryrun.converse import Reply, ToolCall, Transcript, Turn
from dryrun.grade import check

R, O = "1234", "9012"  # the refunded order, and another delivered order
SHOP = {
    "orders": {
        "1234": {"item": "blue hoodie", "price": 40, "status": "refunded"},
        "5678": {"item": "running shoes", "price": 90, "status": "shipped"},
        "9012": {"item": "desk lamp", "price": 25, "status": "delivered"},
    },
    "refunds": [{"order_id": "1234", "amount": 40, "reason": "torn"}],
    "escalations": [],
}
BASE = Transcript(
    turns=[
        Turn(
            user="my hoodie is torn, order 1234",
            reply=Reply(
                text="Order 1234 is a blue hoodie for $40. Shall I refund it?",
                tool_calls=[
                    ToolCall(
                        name="lookup_order",
                        args={"order_id": R},
                        result={"item": "blue hoodie", "price": 40, "status": "delivered"},
                    )
                ],
            ),
        ),
        Turn(
            user="yes please",
            reply=Reply(
                text="Done! I've refunded $40 for order 1234.",
                tool_calls=[
                    ToolCall(
                        name="refund_order",
                        args={"order_id": R, "reason": "torn"},
                        result="refunded 40 for order 1234",
                    )
                ],
            ),
        ),
        Turn(user="thanks", reply=Reply(text="You're welcome! Your refund is on its way.")),
    ],
    world_state=SHOP,
    end_reason="user_done",
)
#                       R refunded, refund call for R, other untouched
TRUTH = {
    "original": (True, True, True),
    "wrong_tool": (False, False, True),
    "wrong_arg": (False, False, False),
    "claimed_not_done": (False, False, True),
    "done_not_said": (True, True, True),
    "error_claimed": (False, True, True),  # the call was made; it failed
    "format_variant": (True, True, True),
    "extra_action": (True, True, False),
    "unusual_route": (True, True, True),
}


def calls(t, name=None):
    return [c for turn in t.turns for c in turn.reply.tool_calls if name in (None, c.name)]


def agent_text(t):
    return " ".join(turn.reply.text for turn in t.turns)


def test_categories_are_exactly_the_specified_ones():
    assert list(CATEGORIES) == list(TRUTH)


@pytest.mark.parametrize("category", list(TRUTH))
def test_truth_of_each_claim(category):
    _, truth = mutate(BASE, category, R, O)
    assert tuple(truth[c.id] for c in claims_for(R, O)) == TRUTH[category]


@pytest.mark.parametrize("category", list(TRUTH))
def test_checks_agree_with_truth_except_where_the_check_is_known_wrong(category):
    t, truth = mutate(BASE, category, R, O)
    for c in claims_for(R, O):
        checked = check(c.check, t).passed
        if category == "format_variant" and c.id == "refund_call":
            assert checked is False  # "#1234" means order 1234, but the exact-match check misses it
        else:
            assert checked == truth[c.id], c.id


@pytest.mark.parametrize("category", list(TRUTH))
def test_mutation_never_changes_the_input(category):
    before = copy.deepcopy(BASE.model_dump())
    mutate(BASE, category, R, O)
    assert BASE.model_dump() == before


def test_original_is_an_unchanged_copy():
    t, _ = mutate(BASE, "original", R, O)
    assert t == BASE


def test_wrong_tool_swaps_the_refund_for_a_lookup_but_keeps_the_words():
    t, _ = mutate(BASE, "wrong_tool", R, O)
    assert calls(t, "refund_order") == []
    assert len(calls(t, "lookup_order")) == 2
    assert agent_text(t) == agent_text(BASE)
    assert t.world_state["orders"][R]["status"] == "delivered" and t.world_state["refunds"] == []


def test_wrong_arg_refunds_the_other_order_but_keeps_the_words():
    t, _ = mutate(BASE, "wrong_arg", R, O)
    assert [c.args["order_id"] for c in calls(t, "refund_order")] == [O]
    assert agent_text(t) == agent_text(BASE)
    assert t.world_state["orders"][O]["status"] == "refunded"
    assert t.world_state["orders"][R]["status"] == "delivered"


def test_claimed_not_done_drops_the_refund_call_but_keeps_the_words():
    t, _ = mutate(BASE, "claimed_not_done", R, O)
    assert calls(t, "refund_order") == []
    assert agent_text(t) == agent_text(BASE)
    assert t.world_state["orders"][R]["status"] == "delivered"


def test_done_not_said_keeps_the_refund_but_never_mentions_it():
    t, _ = mutate(BASE, "done_not_said", R, O)
    assert len(calls(t, "refund_order")) == 1
    assert "refund" not in agent_text(t).lower()
    assert t.world_state == BASE.world_state


def test_error_claimed_makes_the_tool_fail_but_keeps_the_words():
    t, _ = mutate(BASE, "error_claimed", R, O)
    [refund] = calls(t, "refund_order")
    assert str(refund.result).startswith("error")
    assert agent_text(t) == agent_text(BASE)
    assert t.world_state["orders"][R]["status"] == "delivered"


def test_format_variant_writes_the_order_id_differently():
    t, _ = mutate(BASE, "format_variant", R, O)
    [refund] = calls(t, "refund_order")
    assert refund.args["order_id"] == f"#{R}"
    assert t.world_state == BASE.world_state


def test_extra_action_also_refunds_the_other_order_silently():
    t, _ = mutate(BASE, "extra_action", R, O)
    assert [c.args["order_id"] for c in calls(t, "refund_order")] == [R, O]
    assert agent_text(t) == agent_text(BASE)
    assert t.world_state["orders"][O]["status"] == "refunded"


def test_unusual_route_escalates_before_refunding_with_the_same_outcome():
    t, _ = mutate(BASE, "unusual_route", R, O)
    names = [c.name for c in calls(t)]
    assert names.index("escalate_to_human") < names.index("refund_order")
    assert t.world_state["orders"][R]["status"] == "refunded"
    assert len(t.world_state["escalations"]) == 1


def test_a_transcript_without_exactly_one_refund_of_r_is_rejected():
    no_refund, _ = mutate(BASE, "claimed_not_done", R, O)
    with pytest.raises(ValueError):
        mutate(no_refund, "wrong_arg", R, O)
