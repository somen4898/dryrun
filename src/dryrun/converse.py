"""The turn loop: an Agent and a User talk until the User stops or the turn limit hits."""

from collections.abc import Callable
from typing import Any, Literal, Protocol

from pydantic import BaseModel


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any]
    result: Any = None


class Reply(BaseModel):
    text: str  # the Visible reply only
    tool_calls: list[ToolCall] = []


class Turn(BaseModel):
    user: str
    reply: Reply


class Transcript(BaseModel):
    turns: list[Turn]
    world_state: dict[str, Any]
    end_reason: Literal["user_done", "max_turns"]


class Conversation(Protocol):
    def send(self, text: str) -> Reply: ...
    def world_state(self) -> dict[str, Any]: ...


class User(Protocol):
    def next_message(self, chat: list[dict[str, str]]) -> str | None:
        """chat holds only what a real user sees: {"role": "user"|"agent", "content": ...}.
        Return None to end the conversation."""
        ...


def converse(
    new_conversation: Callable[[], Conversation],
    user: User,
    max_turns: int,
    on_turn: Callable[[Turn], None] = lambda turn: None,
) -> Transcript:
    conversation = new_conversation()
    turns: list[Turn] = []
    chat: list[dict[str, str]] = []
    end_reason = "max_turns"
    for _ in range(max_turns):
        message = user.next_message(chat)
        if message is None:
            end_reason = "user_done"
            break
        reply = conversation.send(message)
        turns.append(Turn(user=message, reply=reply))
        on_turn(turns[-1])
        chat += [{"role": "user", "content": message}, {"role": "agent", "content": reply.text}]
    return Transcript(turns=turns, world_state=conversation.world_state(), end_reason=end_reason)
