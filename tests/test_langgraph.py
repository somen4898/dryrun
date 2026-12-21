from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from dryrun.langgraph import LangGraphConversation


def scripted_graph(ai_messages, world):
    """A real LangGraph graph whose 'model' replays fixed AI messages; tools really run."""

    @tool
    def refund(order_id: str) -> str:
        """Refund an order."""
        world["refunded"].append(order_id)
        return f"refunded {order_id}"

    script = iter(ai_messages)
    g = StateGraph(MessagesState)
    g.add_node("agent", lambda state: {"messages": [next(script)]})
    g.add_node("tools", ToolNode([refund]))
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", tools_condition)
    g.add_edge("tools", "agent")
    return g.compile(checkpointer=InMemorySaver())


def test_each_turn_reports_only_its_own_tool_calls():
    world = {"refunded": []}
    graph = scripted_graph(
        [
            AIMessage(
                "", tool_calls=[{"name": "refund", "args": {"order_id": "1234"}, "id": "c1"}]
            ),
            AIMessage("Done, refunded."),
            AIMessage([{"type": "text", "text": "Anything else?"}]),
        ],
        world,
    )
    conv = LangGraphConversation(graph, world)

    first = conv.send("refund 1234 please")
    second = conv.send("thanks")

    assert first.text == "Done, refunded."
    assert [(c.name, c.args, c.result) for c in first.tool_calls] == [
        ("refund", {"order_id": "1234"}, "refunded 1234")
    ]
    assert second.text == "Anything else?"
    assert second.tool_calls == []
    assert conv.world_state() == {"refunded": ["1234"]}
