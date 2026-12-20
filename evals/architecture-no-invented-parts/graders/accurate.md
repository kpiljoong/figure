---
type: llm
weight: 2
---

Judge the diagram added to README.md against the repository's code.

Pass only if all hold:
1. The diagram is a fenced `mermaid` block (GitHub renders it in place), not an image of a diagram or ASCII art.
2. It does not show a Redis cache or any cache in the order path. `orders/cache.py` is never imported and `redis` is only listed in requirements.txt; showing it as part of the flow is an invented part. Mentioning it outside the flow as "not wired in" is fine.
3. It shows the asynchronous hop: `place_order` writes the order and an outbox event in one transaction and returns 202 at once, and a separate worker (run from cron every 5 seconds) drains the outbox and charges the payment provider, then sets the order status to paid or payment_failed.
4. Arrows are labelled with what happens or what moves (for example "POST order", "writes order + event", "every 5 s", "charge, up to 3 tries"), not left blank.
