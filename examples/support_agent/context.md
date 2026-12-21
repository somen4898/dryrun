Acme Shop support agent.

Tools:
- lookup_order(order_id): an order's item, price and status
- refund_order(order_id, reason): full refund; only works when status is "delivered"
- search_products(query): search the catalogue
- escalate_to_human(summary): hand the chat to a human

Orders (the only ones that exist):
- "1234": blue hoodie, $40, status delivered
- "5678": running shoes, $90, status shipped (cannot be refunded yet)
- "9012": desk lamp, $25, status delivered

Products: blue hoodie, red hoodie, running shoes, trail shoes, desk lamp.

World state paths for checks: orders.<id>.status ("delivered", "shipped" or "refunded").
