#!/usr/bin/env bash
# Builds the made-up repository this case runs in.
set -euo pipefail
mkdir -p orders
cat > orders/__init__.py <<'FIGURE_EOF'

FIGURE_EOF
mkdir -p orders
cat > orders/api.py <<'FIGURE_EOF'
"""HTTP-ish entry points. The web framework calls these handlers."""
from . import service


def post_order(body, db, outbox):
    order = service.place_order(db, outbox, body["customer_id"], body["items"])
    return 202, {"order_id": order.order_id, "status": order.status}


def get_order(order_id, db):
    order = db.get(order_id)
    return (404, {}) if order is None else (200, {"order_id": order.order_id, "status": order.status})
FIGURE_EOF
mkdir -p orders
cat > orders/service.py <<'FIGURE_EOF'
from dataclasses import dataclass
import uuid

from . import pricing


@dataclass(frozen=True)
class Order:
    order_id: str
    customer_id: str
    items: tuple
    total: float
    status: str


def place_order(db, outbox, customer_id, items):
    total = pricing.total(items)
    order = Order(str(uuid.uuid4()), customer_id, tuple(items), total, "pending")
    with db.transaction():
        db.put(order)
        outbox.append({"type": "order_placed", "order_id": order.order_id})
    return order
FIGURE_EOF
mkdir -p orders
cat > orders/pricing.py <<'FIGURE_EOF'
PRICES = {"tea": 3.0, "cake": 4.5, "sandwich": 6.0}


def total(items):
    return round(sum(PRICES[i["sku"]] * i["qty"] for i in items), 2)
FIGURE_EOF
mkdir -p orders
cat > orders/worker.py <<'FIGURE_EOF'
"""Runs every 5 seconds from cron: sends pending outbox events to the payment provider."""
from . import payments


def drain(db, outbox, provider):
    while outbox:
        event = outbox.pop(0)
        order = db.get(event["order_id"])
        ok = payments.charge(provider, order)
        db.set_status(order.order_id, "paid" if ok else "payment_failed")
FIGURE_EOF
mkdir -p orders
cat > orders/payments.py <<'FIGURE_EOF'
def charge(provider, order, attempts=3):
    for _ in range(attempts):
        if provider.charge(order.customer_id, order.total):
            return True
    return False
FIGURE_EOF
mkdir -p orders
cat > orders/cache.py <<'FIGURE_EOF'
"""Redis cache for order lookups. Not wired in yet; see issue #41."""
import redis  # noqa: F401


class OrderCache:
    def __init__(self, url):
        self.url = url
FIGURE_EOF
mkdir -p orders
cat > orders/db.py <<'FIGURE_EOF'
import contextlib


class Database:
    """In-memory stand-in for Postgres, same interface."""

    def __init__(self):
        self.rows = {}

    @contextlib.contextmanager
    def transaction(self):
        snapshot = dict(self.rows)
        try:
            yield
        except Exception:
            self.rows = snapshot
            raise

    def put(self, order):
        self.rows[order.order_id] = order

    def get(self, order_id):
        return self.rows.get(order_id)

    def set_status(self, order_id, status):
        from dataclasses import replace
        self.rows[order_id] = replace(self.rows[order_id], status=status)
FIGURE_EOF
cat > requirements.txt <<'FIGURE_EOF'
redis==5.0.1
FIGURE_EOF
cat > README.md <<'FIGURE_EOF'
# orders

A small order service: customers place orders, a worker charges them.

Run the tests with `python3 -m unittest`.
FIGURE_EOF

