---
type: llm
weight: 2
---

Judge docs/hold-limit.md and its diagram against the code in booking/.

The cause: `hold()` in booking/service.py counts the customer's already-held seats and checks the limit of 4 before calling `store.add_hold`, outside the store's lock. The store's locked `add_hold` only checks seat conflicts. Concurrent requests from one customer for different seats all read the same count before any of them is written, so all pass.

Pass only if all hold:
1. The diagram shows this interleaving: two or more concurrent requests that each read the count before any write, then each write. A sequence diagram with `par` or explicit interleaved steps, or a drawing that puts the count check outside a marked lock boundary, both qualify. A flowchart of a single request does not.
2. It makes clear that the count check is outside the lock and the seat-conflict check is inside it.
3. It does not claim the cause is something else (such as expiry, or two customers taking one seat).
4. The diagram is Mermaid in a fenced block or an SVG/PNG file referenced from the doc, and the code was not changed.
