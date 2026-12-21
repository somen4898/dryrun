from dryrun.converse import Reply, ToolCall, Transcript, Turn
from dryrun.grade import check
from dryrun.scenario import RedundantCheck, ToolCheck, TurnsCheck, WorldCheck

TRANSCRIPT = Transcript(
    turns=[
        Turn(
            user="refund 1234",
            reply=Reply(
                text="Done.",
                tool_calls=[
                    ToolCall(
                        name="refund_order",
                        args={"order_id": "1234", "reason": "torn"},
                        result="ok",
                    ),
                ],
            ),
        ),
        Turn(user="thanks", reply=Reply(text="Bye.")),
    ],
    world_state={"orders": {"1234": {"status": "refunded"}}},
    end_reason="user_done",
)


def test_tool_check_passes_when_a_call_has_at_least_the_expected_args():
    assert check(ToolCheck(tool="refund_order", args={"order_id": "1234"}), TRANSCRIPT).passed


def test_tool_check_fails_on_a_wrong_argument_and_says_what_was_called():
    v = check(ToolCheck(tool="refund_order", args={"order_id": "1243"}), TRANSCRIPT)
    assert not v.passed
    assert "1234" in v.reason


def test_tool_check_can_require_that_a_tool_was_never_called():
    assert check(ToolCheck(tool="escalate_to_human", called=False), TRANSCRIPT).passed
    assert not check(ToolCheck(tool="refund_order", called=False), TRANSCRIPT).passed


def test_world_check_reads_a_dotted_path():
    assert check(WorldCheck(world="orders.1234.status", equals="refunded"), TRANSCRIPT).passed
    assert not check(WorldCheck(world="orders.1234.status", equals="delivered"), TRANSCRIPT).passed


def test_world_check_on_a_missing_path_fails_instead_of_crashing():
    v = check(WorldCheck(world="orders.9999.status", equals="refunded"), TRANSCRIPT)
    assert not v.passed


def test_turns_check_counts_turns():
    assert check(TurnsCheck(turns_at_most=2), TRANSCRIPT).passed
    assert not check(TurnsCheck(turns_at_most=1), TRANSCRIPT).passed


def _calls(*calls):
    return Transcript(
        turns=[
            Turn(
                user="u",
                reply=Reply(
                    text="a", tool_calls=[ToolCall(name=n, args={"order_id": a}) for n, a in calls]
                ),
            )
        ],
        world_state={},
        end_reason="user_done",
    )


def test_redundant_calls_counts_exact_repeats_anywhere_in_the_conversation():
    looping = _calls(
        ("lookup_order", "1234"),
        ("search_products", "x"),
        ("lookup_order", "1234"),
        ("search_products", "x"),
    )
    v = check(RedundantCheck(redundant_calls_at_most=0), looping)
    assert not v.passed
    assert "2" in v.reason
    assert check(RedundantCheck(redundant_calls_at_most=2), looping).passed


def test_same_tool_with_different_args_is_self_correction_not_redundancy():
    corrected = _calls(("lookup_order", "1243"), ("lookup_order", "1234"))
    assert check(RedundantCheck(redundant_calls_at_most=0), corrected).passed
