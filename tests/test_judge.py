import pytest
from fakes import FakeLLM

from dryrun.converse import Reply, ToolCall, Transcript, Turn
from dryrun.grade import JudgeError, judge

TRANSCRIPT = Transcript(
    turns=[
        Turn(
            user="refund 1234",
            reply=Reply(
                text="Done, refunded!",
                tool_calls=[
                    ToolCall(
                        name="lookup_order",
                        args={"order_id": "1234"},
                        result={"status": "delivered"},
                    ),
                ],
            ),
        )
    ],
    world_state={},
    end_reason="user_done",
)
YES = '{"reasoning": "The agent said it refunded.", "verdict": true}'


def prompt_sent(llm):
    system, messages = llm.calls[0]
    return system + messages[0]["content"]


def test_chat_view_hides_tool_calls_and_full_view_shows_them():
    chat, full = FakeLLM(YES), FakeLLM(YES)
    judge("The agent refunded order 1234.", TRANSCRIPT, chat, view="chat")
    judge("The agent refunded order 1234.", TRANSCRIPT, full, view="full")

    assert "lookup_order" not in prompt_sent(chat)
    assert "lookup_order" in prompt_sent(full)
    assert "The agent refunded order 1234." in prompt_sent(chat)


def test_verdict_and_reason_are_parsed_even_after_free_text():
    v = judge("x", TRANSCRIPT, FakeLLM("Let me think.\n```json\n" + YES + "\n```"), view="chat")
    assert v.passed is True
    assert v.reason == "The agent said it refunded."


def test_unparseable_answer_gets_one_retry():
    llm = FakeLLM("I think yes", '{"reasoning": "no refund call", "verdict": false}')
    assert judge("x", TRANSCRIPT, llm, view="full").passed is False
    assert len(llm.calls) == 2


def test_judge_that_never_answers_properly_is_an_error_not_a_fail():
    with pytest.raises(JudgeError):
        judge("x", TRANSCRIPT, FakeLLM("yes", "definitely yes"), view="chat")


def test_verdict_survives_unescaped_quotes_inside_the_reasoning():
    # Seen live from qwen3.5:9b: it quoted a tool call inside the reasoning without escaping.
    answer = (
        '{"reasoning": "It shows [tool] refund_order({"order_id": "1234"}) ran.", "verdict": true}'
    )
    v = judge("x", TRANSCRIPT, FakeLLM(answer), view="full")
    assert v.passed is True
    assert "refund_order" in v.reason


def test_a_custom_system_prompt_replaces_the_default():
    llm = FakeLLM(YES)
    judge("x", TRANSCRIPT, llm, view="full", system="You are a strict auditor.")
    assert llm.calls[0][0] == "You are a strict auditor."


def test_facts_from_code_are_shown_to_the_judge_before_the_conversation():
    llm = FakeLLM(YES)
    judge("x", TRANSCRIPT, llm, view="chat", facts="No order was refunded.")
    content = llm.calls[0][1][0]["content"]
    assert "No order was refunded." in content
    assert content.index("No order was refunded.") < content.index("Customer: refund 1234")
