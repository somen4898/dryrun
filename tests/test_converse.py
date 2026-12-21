from dryrun.converse import Reply, ToolCall, converse
from dryrun.users import ScriptedUser


class FakeConversation:
    """Replies 'echo: <msg>' and pretends to call a tool on every turn."""

    def __init__(self):
        self.world = {"calls": 0}

    def send(self, text):
        self.world["calls"] += 1
        return Reply(
            text=f"echo: {text}",
            tool_calls=[ToolCall(name="lookup", args={"q": text}, result="ok")],
        )

    def world_state(self):
        return dict(self.world)


def test_scripted_conversation_runs_every_line_then_stops():
    t = converse(FakeConversation, ScriptedUser(["hi", "bye"]), max_turns=10)

    assert [turn.user for turn in t.turns] == ["hi", "bye"]
    assert [turn.reply.text for turn in t.turns] == ["echo: hi", "echo: bye"]
    assert t.end_reason == "user_done"
    assert t.world_state == {"calls": 2}


def test_turn_limit_ends_a_conversation_the_user_would_continue():
    t = converse(FakeConversation, ScriptedUser(["a", "b", "c"]), max_turns=2)

    assert len(t.turns) == 2
    assert t.end_reason == "max_turns"


def test_user_never_sees_tool_calls():
    seen = []

    class SpyUser:
        def next_message(self, chat):
            seen.append(list(chat))
            return None if chat else "hi"

    converse(FakeConversation, SpyUser(), max_turns=5)

    assert seen[-1] == [{"role": "user", "content": "hi"}, {"role": "agent", "content": "echo: hi"}]


def test_each_turn_is_reported_as_it_happens():
    seen = []
    converse(FakeConversation, ScriptedUser(["hi", "bye"]), max_turns=10, on_turn=seen.append)
    assert [turn.user for turn in seen] == ["hi", "bye"]
