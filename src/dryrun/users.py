"""Users: who talks to the Agent. Scripted (fixed lines) or simulated (an LLM playing a Persona)."""

from typing import Literal, Protocol

from pydantic import BaseModel

STOP = "DONE"
_BROKE_CHARACTER = ("as an ai", "language model", "i'd be happy to help", "how can i assist")

_REVEAL = {
    "incremental": "Reveal your goal a piece at a time, only as the conversation needs it.",
    "upfront": "State your whole goal, with all details, straight away.",
    "evasive": "Volunteer nothing. Answer only exactly what you are asked, minimally.",
}


class LLM(Protocol):
    def complete(self, system: str, messages: list[dict[str, str]]) -> str: ...


class Persona(BaseModel):
    goal: str
    tone: str = "neutral"
    knowledge: str = "average customer"
    reveal: Literal["incremental", "upfront", "evasive"] = "incremental"
    opening: str | None = None


class ScriptedUser:
    def __init__(self, lines: list[str]):
        self._lines = lines

    def next_message(self, chat: list[dict[str, str]]) -> str | None:
        sent = len(chat) // 2
        return self._lines[sent] if sent < len(self._lines) else None


class SimulatedUser:
    def __init__(self, persona: Persona, llm: LLM):
        self._persona = persona
        self._llm = llm

    def next_message(self, chat: list[dict[str, str]]) -> str | None:
        if not chat and self._persona.opening:
            return self._persona.opening
        # The LLM plays the user, so from its side the agent is "user" and it is "assistant".
        messages = [
            {"role": "assistant" if m["role"] == "user" else "user", "content": m["content"]}
            for m in chat
        ]
        reply = self._llm.complete(self._system_prompt(), messages).strip()
        if any(p in reply.lower() for p in _BROKE_CHARACTER):
            reminder = {"role": "user", "content": "(Stay in character: you are the customer.)"}
            reply = self._llm.complete(self._system_prompt(), messages + [reminder]).strip()
        return None if reply == STOP else reply

    def _system_prompt(self) -> str:
        p = self._persona
        return (
            "You are a customer chatting with a company's support agent. You are the customer, "
            "never the agent: you ask for help, you never offer it.\n"
            f"Your goal: {p.goal}\nYour tone: {p.tone}\nWhat you know: {p.knowledge}\n"
            f"{_REVEAL[p.reveal]}\n"
            "You only see the agent's messages, nothing else. Reply in 1-3 short sentences, "
            "like a real person typing in a chat box.\n"
            f"When your goal is done, or you give up, reply with exactly: {STOP}"
        )
