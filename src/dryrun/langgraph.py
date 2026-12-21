"""Wraps a compiled LangGraph graph (with a checkpointer) as a Conversation."""

import copy
import uuid
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage

from dryrun.converse import Reply, ToolCall


def _text(content: str | list) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)


class LangGraphConversation:
    def __init__(self, graph: Any, world: dict[str, Any] | None = None):
        self._graph = graph
        self._world = world if world is not None else {}
        self._config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        self._seen = 0  # messages already in the thread before this turn

    def send(self, text: str) -> Reply:
        messages = self._graph.invoke({"messages": [("user", text)]}, self._config)["messages"]
        new, self._seen = messages[self._seen :], len(messages)
        results = {m.tool_call_id: m.content for m in new if isinstance(m, ToolMessage)}
        calls = [
            ToolCall(name=c["name"], args=c["args"], result=results.get(c["id"]))
            for m in new
            if isinstance(m, AIMessage)
            for c in m.tool_calls
        ]
        last_ai = next((m for m in reversed(new) if isinstance(m, AIMessage)), None)
        return Reply(text=_text(last_ai.content) if last_ai else "", tool_calls=calls)

    def world_state(self) -> dict[str, Any]:
        return copy.deepcopy(self._world)
