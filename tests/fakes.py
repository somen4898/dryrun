class FakeLLM:
    """Returns canned responses in order and records every call."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def complete(self, system, messages):
        self.calls.append((system, messages))
        return self.responses.pop(0)
