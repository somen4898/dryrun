class FakeLLM:
    """Returns canned responses in order (repeating the last) and records every call."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def complete(self, system, messages):
        self.calls.append((system, messages))
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
