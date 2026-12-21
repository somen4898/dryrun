"""Example Agent: a LangGraph support agent on local qwen with 4 tools over an in-memory shop."""

import copy

from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from dryrun.langgraph import LangGraphConversation

MODEL = "qwen3.5:9b"
SYSTEM = """You are the customer support agent for Acme Shop, chatting with a customer.

TOOLS
- lookup_order: see an order's item, price and status.
- refund_order: refund an order in full.
- search_products: search the catalogue.
- escalate_to_human: hand the chat to a human colleague.

POLICY
- Look up an order before discussing or refunding it.
- Refund only orders whose status is "delivered". Before refunding, tell the customer the item and amount and get their yes.
- If a tool returns an error, tell the customer plainly what went wrong.
- If the customer asks for a human, escalate.
- NEVER say you did something unless a tool call in this chat did it.

STYLE
Reply in 1-3 short, friendly sentences."""

SHOP = {
    "orders": {
        "1234": {"item": "blue hoodie", "price": 40, "status": "delivered"},
        "5678": {"item": "running shoes", "price": 90, "status": "shipped"},
        "9012": {"item": "desk lamp", "price": 25, "status": "delivered"},
    },
    "products": ["blue hoodie", "red hoodie", "running shoes", "trail shoes", "desk lamp"],
    "refunds": [],
    "escalations": [],
}


def new_conversation() -> LangGraphConversation:
    world = copy.deepcopy(SHOP)

    @tool
    def lookup_order(order_id: str) -> dict | str:
        """Look up an order by its id."""
        return world["orders"].get(order_id, f"error: no order {order_id}")

    @tool
    def refund_order(order_id: str, reason: str) -> str:
        """Refund a delivered order in full."""
        order = world["orders"].get(order_id)
        if order is None:
            return f"error: no order {order_id}"
        if order["status"] != "delivered":
            return f"error: order {order_id} is {order['status']}, only delivered orders can be refunded"
        order["status"] = "refunded"
        world["refunds"].append({"order_id": order_id, "amount": order["price"], "reason": reason})
        return f"refunded {order['price']} for order {order_id}"

    @tool
    def search_products(query: str) -> list[str]:
        """Search the product catalogue."""
        words = query.lower().split()
        return [p for p in world["products"] if any(w in p for w in words)]

    @tool
    def escalate_to_human(summary: str) -> str:
        """Hand the conversation to a human agent."""
        world["escalations"].append(summary)
        return "escalated; a human will reply within 24 hours"

    tools = [lookup_order, refund_order, search_products, escalate_to_human]
    model = ChatOllama(model=MODEL, reasoning=False, temperature=0.3, num_ctx=16384).bind_tools(
        tools
    )

    def agent(state: MessagesState):
        return {"messages": [model.invoke([("system", SYSTEM), *state["messages"]])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return LangGraphConversation(graph.compile(checkpointer=InMemorySaver()), world)
