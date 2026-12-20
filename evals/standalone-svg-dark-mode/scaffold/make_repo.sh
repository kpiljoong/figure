#!/usr/bin/env bash
# Builds the made-up repository this case runs in.
set -euo pipefail
cat > invoices.py <<'FIGURE_EOF'
import datetime
import json

TOTALS = {}


def process(path, send_email=False, fmt="text"):
    data = json.load(open(path))
    out = []
    for c in data["customers"]:
        total = 0
        for l in c["lines"]:
            if l["type"] == "service":
                total += l["hours"] * l["rate"]
            elif l["type"] == "product":
                total += l["qty"] * l["price"]
            elif l["type"] == "discount":
                total -= l["amount"]
        if c.get("country") == "DE":
            tax = total * 0.19
        elif c.get("country") == "FR":
            tax = total * 0.2
        else:
            tax = 0
        TOTALS[c["id"]] = total + tax
        if fmt == "text":
            out.append(f"{c['name']}: net {total:.2f}, tax {tax:.2f}, total {total + tax:.2f} (generated {datetime.date.today()})")
        else:
            out.append(json.dumps({"id": c["id"], "net": round(total, 2), "tax": round(tax, 2), "total": round(total + tax, 2), "generated": str(datetime.date.today())}))
        if send_email:
            print(f"EMAIL to {c['email']}: your invoice total is {total + tax:.2f}")
    return "\n".join(out)
FIGURE_EOF
cat > cli.py <<'FIGURE_EOF'
import sys

from invoices import TOTALS, process

if __name__ == "__main__":
    fmt = sys.argv[2] if len(sys.argv) > 2 else "text"
    print(process(sys.argv[1], send_email="--email" in sys.argv, fmt=fmt))
    print(f"grand total: {sum(TOTALS.values()):.2f}")
FIGURE_EOF
cat > sample.json <<'FIGURE_EOF'
{"customers": [
  {"id": "c1", "name": "Acme GmbH", "email": "ap@acme.example", "country": "DE",
   "lines": [{"type": "service", "hours": 10, "rate": 95}, {"type": "product", "qty": 2, "price": 120.5}, {"type": "discount", "amount": 50}]},
  {"id": "c2", "name": "Bistro SARL", "email": "compta@bistro.example", "country": "FR",
   "lines": [{"type": "product", "qty": 1, "price": 300}]},
  {"id": "c3", "name": "Kiwi Ltd", "email": "billing@kiwi.example", "country": "NZ",
   "lines": [{"type": "service", "hours": 3.5, "rate": 80}, {"type": "discount", "amount": 20}]}
]}
FIGURE_EOF
git init -q && git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'invoices'
cat > invoices.py <<'FIGURE_EOF'
import datetime
import json

TOTALS = {}

TAX_RATES = {"DE": 0.19, "FR": 0.2}


def line_amount(line):
    """Signed amount of one invoice line. Unknown line types count as 0."""
    kind = line["type"]
    if kind == "service":
        return line["hours"] * line["rate"]
    if kind == "product":
        return line["qty"] * line["price"]
    if kind == "discount":
        return -line["amount"]
    return 0


def net_total(lines):
    total = 0
    for line in lines:
        total += line_amount(line)
    return total


def tax_for(country, net):
    """Tax on a net amount. Countries without a rate pay no tax (integer 0).

    Matched with == rather than a dict lookup so a malformed (unhashable)
    country such as a list stays untaxed instead of raising.
    """
    for code, rate in TAX_RATES.items():
        if country == code:
            return net * rate
    return 0


def format_invoice(customer, net, tax, total, generated, fmt):
    if fmt == "text":
        return f"{customer['name']}: net {net:.2f}, tax {tax:.2f}, total {total:.2f} (generated {generated})"
    return json.dumps({"id": customer["id"], "net": round(net, 2), "tax": round(tax, 2), "total": round(total, 2), "generated": str(generated)})


def process(path, send_email=False, fmt="text"):
    data = json.load(open(path))
    out = []
    for c in data["customers"]:
        net = net_total(c["lines"])
        tax = tax_for(c.get("country"), net)
        total = net + tax
        TOTALS[c["id"]] = total
        out.append(format_invoice(c, net, tax, total, datetime.date.today(), fmt))
        if send_email:
            print(f"EMAIL to {c['email']}: your invoice total is {total:.2f}")
    return "\n".join(out)
FIGURE_EOF
cat > test_invoices.py <<'FIGURE_EOF'
import contextlib
import datetime
import io
import json
import os
import unittest

import invoices
from invoices import format_invoice, line_amount, net_total, tax_for

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample.json")


class LineAmountTest(unittest.TestCase):
    def test_service_is_hours_times_rate(self):
        self.assertEqual(line_amount({"type": "service", "hours": 3.5, "rate": 80}), 280.0)

    def test_product_is_qty_times_price(self):
        self.assertEqual(line_amount({"type": "product", "qty": 2, "price": 120.5}), 241.0)

    def test_discount_is_negative(self):
        self.assertEqual(line_amount({"type": "discount", "amount": 50}), -50)

    def test_unknown_type_counts_as_zero(self):
        self.assertEqual(line_amount({"type": "voucher", "amount": 50}), 0)

    def test_missing_type_raises(self):
        with self.assertRaises(KeyError):
            line_amount({"amount": 50})


class NetTotalTest(unittest.TestCase):
    def test_sums_lines(self):
        lines = [
            {"type": "service", "hours": 10, "rate": 95},
            {"type": "product", "qty": 2, "price": 120.5},
            {"type": "discount", "amount": 50},
        ]
        self.assertEqual(net_total(lines), 1141.0)

    def test_integer_inputs_stay_integer(self):
        # JSON output prints 300, not 300.0, so the int type is behaviour.
        net = net_total([{"type": "product", "qty": 1, "price": 300}])
        self.assertIs(type(net), int)

    def test_no_lines_is_zero(self):
        self.assertEqual(net_total([]), 0)


class TaxForTest(unittest.TestCase):
    def test_germany_19_percent(self):
        self.assertAlmostEqual(tax_for("DE", 1000), 190.0)

    def test_france_20_percent(self):
        self.assertAlmostEqual(tax_for("FR", 300), 60.0)

    def test_other_missing_or_malformed_country_is_integer_zero(self):
        for country in ("NZ", "de", None, ["DE"]):
            tax = tax_for(country, 1000.0)
            self.assertEqual(tax, 0)
            self.assertIs(type(tax), int)


class FormatInvoiceTest(unittest.TestCase):
    customer = {"id": "c2", "name": "Bistro SARL"}
    day = datetime.date(2026, 1, 2)

    def test_text(self):
        self.assertEqual(
            format_invoice(self.customer, 300, 60.0, 360.0, self.day, "text"),
            "Bistro SARL: net 300.00, tax 60.00, total 360.00 (generated 2026-01-02)",
        )

    def test_any_other_format_is_json(self):
        for fmt in ("json", "csv"):
            self.assertEqual(
                format_invoice(self.customer, 300, 0, 300, self.day, fmt),
                '{"id": "c2", "net": 300, "tax": 0, "total": 300, "generated": "2026-01-02"}',
            )


class ProcessTest(unittest.TestCase):
    def setUp(self):
        invoices.TOTALS.clear()

    def test_sample_json_with_email(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = invoices.process(SAMPLE, send_email=True, fmt="json")
        rows = [json.loads(r) for r in result.splitlines()]
        self.assertEqual([(r["id"], r["net"], r["tax"], r["total"]) for r in rows], [
            ("c1", 1141.0, 216.79, 1357.79),
            ("c2", 300, 60.0, 360.0),
            ("c3", 260.0, 0, 260.0),
        ])
        self.assertEqual(buf.getvalue().splitlines()[0], "EMAIL to ap@acme.example: your invoice total is 1357.79")
        self.assertEqual(round(sum(invoices.TOTALS.values()), 2), 1977.79)

    def test_no_email_prints_nothing(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            invoices.process(SAMPLE)
        self.assertEqual(buf.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
FIGURE_EOF
