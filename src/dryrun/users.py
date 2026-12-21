"""Users: who talks to the Agent. Scripted (fixed lines) or simulated (an LLM playing a Persona)."""

from typing import Literal, Protocol

from pydantic import BaseModel

STOP = "DONE"
_BROKE_CHARACTER = ("as an ai", "language model", "i'd be happy to help", "how can i assist")

_REVEAL = {
    "incremental": "Reveal your goal one piece at a time. Give a detail only when the agent "
    "asks for it or the conversation needs it.",
    "upfront": "Say your whole goal, with every detail you know, in your first message.",
    "evasive": "Volunteer nothing. Answer only exactly what the agent asks, in as few words "
    "as possible.",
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
        return f"""You are role-playing a CUSTOMER in a text chat with a shop's support agent. The other side of the chat is the agent. You write only the customer's next message.

WHO YOU ARE
- Goal: {p.goal}
- Tone: {p.tone}
- What you know: {p.knowledge}

RULES
- {_REVEAL[p.reveal]}
- Write 1-2 short sentences, the way people type in a chat box.
- Stay in your tone the whole time.
- Use only facts from WHO YOU ARE. If the agent asks for something you don't know, say you don't know. NEVER invent order numbers, photos, attachments, or emails.
- You are the customer. NEVER offer help, explain shop policy, or speak as the agent.
- When your goal is fully done, or the agent has clearly failed twice and you give up, reply with only the word {STOP}.

EXAMPLES OF GOOD CUSTOMER MESSAGES
- "it's order 1234"
- "yes go ahead"
- "that's not what I asked, I want my money back"
- "{STOP}\""""
