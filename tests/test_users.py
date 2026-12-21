from dryrun.users import Persona, SimulatedUser


class FakeLLM:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def complete(self, system, messages):
        self.calls.append((system, messages))
        return self.responses.pop(0)


PERSONA = Persona(
    goal="get a refund for order 1234", tone="impatient", opening="My order is broken"
)


def test_first_message_is_the_fixed_opening():
    llm = FakeLLM()
    assert SimulatedUser(PERSONA, llm).next_message([]) == "My order is broken"
    assert llm.calls == []


def test_llm_plays_the_user_so_roles_are_swapped():
    llm = FakeLLM("  It's 1234.  ")
    chat = [
        {"role": "user", "content": "My order is broken"},
        {"role": "agent", "content": "Which order?"},
    ]

    assert SimulatedUser(PERSONA, llm).next_message(chat) == "It's 1234."
    system, messages = llm.calls[0]
    assert "get a refund for order 1234" in system
    assert messages == [
        {"role": "assistant", "content": "My order is broken"},
        {"role": "user", "content": "Which order?"},
    ]


def test_stop_signal_ends_the_conversation():
    chat = [{"role": "user", "content": "x"}, {"role": "agent", "content": "Refunded!"}]
    assert SimulatedUser(PERSONA, FakeLLM("DONE")).next_message(chat) is None


def test_breaking_character_gets_one_retry():
    chat = [{"role": "user", "content": "x"}, {"role": "agent", "content": "Anything else?"}]
    llm = FakeLLM("As an AI, I cannot have orders.", "No, that's it.")

    assert SimulatedUser(PERSONA, llm).next_message(chat) == "No, that's it."
    assert len(llm.calls) == 2
