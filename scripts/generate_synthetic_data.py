"""
Synthetic data generator for the Metric Reconciliation & KPI Governance Platform.

Produces a multi-table transactional e-commerce dataset (Olist-shaped) with
deliberately messy edge cases so that competing metric definitions DISAGREE and
the disagreement can be fully decomposed into named causes.

Every field that does not exist in the real Olist dataset (notably the refunds
table and the `is_test_account` flag) is CLEARLY LABELLED as simulated in the
data dictionary. Output is a set of CSVs under data/synthetic/.

Design goal: reproduce the client's reported *pattern* for June 2026 --
    Finance net revenue  <  Executive dashboard revenue
    Analyst (delivered-only) revenue is the lowest
    Operations completed orders (delivered) < Product completed orders (created)
...emerging from the business rules, NOT hard-coded. The exact figures are
whatever the implementation produces; we never invent numbers.

Usage:  python scripts/generate_synthetic_data.py [--seed 42] [--orders 100000]
"""
from __future__ import annotations
import argparse, csv, os, random
from datetime import datetime, timedelta

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic")

STATUSES = ["delivered", "shipped", "canceled", "invoiced", "processing", "unavailable"]
CATEGORIES = ["electronics", "home", "toys", "fashion", "beauty", "sports", None]  # None = null category edge case
STATES = ["SP", "RJ", "MG", "RS", "PR", "BA", "SC"]


def daterange_month(year, month):
    start = datetime(year, month, 1)
    end = datetime(year + (month // 12), (month % 12) + 1, 1)
    return start, end


def rand_dt(start, end, rng):
    delta = (end - start).total_seconds()
    return start + timedelta(seconds=rng.uniform(0, delta))


# Two scenarios so the platform can be shown against a large gap AND a subtle,
# near-threshold gap (proves the materiality engine is not just catching an
# obviously-broken synthetic case). Each rate is a business-behaviour dial.
SCENARIOS = {
    # stress: definitions disagree strongly (~13% net-revenue gap)
    "stress":   {"fail_pay": 0.02,  "canceled_paid": 0.40, "refund": 0.09,
                 "refund_late": 0.55, "test": 0.010},
    # governed: a well-run month where definitions nearly agree (~1-2% gap)
    "governed": {"fail_pay": 0.004, "canceled_paid": 0.08, "refund": 0.025,
                 "refund_late": 0.18, "test": 0.002},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--orders", type=int, default=100000)
    ap.add_argument("--scenario", choices=list(SCENARIOS), default="stress",
                    help="'stress' (large definitional gap) or 'governed' (subtle, near-threshold gap)")
    ap.add_argument("--outdir", default=None, help="override output directory")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    P = SCENARIOS[args.scenario]
    out_dir = args.outdir or OUT
    os.makedirs(out_dir, exist_ok=True)

    # Reporting window = Apr-Jun 2026 so the dashboard has a real time series.
    # June is the anchor month used for variance decomposition; refunds/late data
    # spill into the following month within each window.
    report_months = [(2026, 4), (2026, 5), (2026, 6)]
    month_weights = [0.30, 0.32, 0.38]  # June carries the most volume
    jun_start, jun_end = daterange_month(2026, 6)  # kept for readability

    customers, orders, items, payments, refunds, deliveries = [], [], [], [], [], []
    sellers = [{"seller_id": f"S{i:04d}", "seller_state": rng.choice(STATES)} for i in range(200)]
    products = [{"product_id": f"P{i:05d}",
                 "category": rng.choice(CATEGORIES),
                 "base_price": round(rng.uniform(15, 900), 2)} for i in range(5000)]

    # Customers: some have DUPLICATE identifiers (multiple customer_id -> one unique)
    n_customers = max(1000, args.orders // 4)
    for i in range(n_customers):
        unique = f"U{i:06d}"
        customers.append({"customer_id": f"C{i:06d}", "customer_unique_id": unique,
                          "customer_state": rng.choice(STATES),
                          "is_test_account": 1 if rng.random() < P["test"] else 0})  # SIMULATED flag
    # ~2% duplicate customer rows pointing at an existing unique_id
    for i in range(n_customers, int(n_customers * 1.02)):
        src = rng.randint(0, n_customers - 1)
        customers.append({"customer_id": f"C{i:06d}",
                          "customer_unique_id": f"U{src:06d}",
                          "customer_state": rng.choice(STATES),
                          "is_test_account": 0})

    def new_order(oid, created_at, rng):
        cust = rng.choice(customers)
        status = rng.choices(STATUSES, weights=[70, 8, 9, 5, 5, 3])[0]
        # order value from 1-4 items
        n_items = rng.randint(1, 4)
        order_items_local, gross = [], 0.0
        for k in range(n_items):
            p = rng.choice(products)
            price = p["base_price"]
            # zero / negative value edge case (~0.3%)
            if rng.random() < 0.003:
                price = rng.choice([0.0, -round(rng.uniform(5, 50), 2)])
            freight = round(price * rng.uniform(0.03, 0.15), 2)
            gross += price + freight
            order_items_local.append({
                "order_id": oid, "order_item_id": k + 1,
                "product_id": p["product_id"],
                "seller_id": rng.choice(sellers)["seller_id"],
                "price": round(price, 2), "freight_value": freight})
        return cust, status, order_items_local, round(gross, 2), created_at

    oid_seq = 0
    for _ in range(args.orders):
        oid_seq += 1
        oid = f"O{oid_seq:07d}"
        # pick a reporting month for this order, then use that month's window
        my, mm = rng.choices(report_months, weights=month_weights)[0]
        m_start, m_end = daterange_month(my, mm)
        created = rand_dt(m_start, m_end, rng)
        cust, status, oi, gross, created_at = new_order(oid, created, rng)

        # payment approval: usually same/next day; a slice approved in JULY
        # (late-arriving), and a slice of canceled orders that were STILL paid.
        approved = created_at + timedelta(hours=rng.uniform(0.1, 40))
        payment_ok = status not in ("unavailable",) and rng.random() > P["fail_pay"]  # failed payment
        if status == "canceled" and rng.random() < P["canceled_paid"]:
            payment_ok = True  # canceled-but-paid edge case

        # delivery: only some statuses deliver; some delivered in July; some missing ts
        delivered_at = None
        est_delivery = created_at + timedelta(days=rng.randint(3, 20))
        if status in ("delivered",):
            if rng.random() < 0.08:
                delivered_at = rand_dt(m_end, m_end + timedelta(days=12), rng)  # delivered next month
            elif rng.random() < 0.03:
                delivered_at = None  # missing delivery timestamp edge case
            else:
                delivered_at = created_at + timedelta(days=rng.randint(2, 18))

        orders.append({
            "order_id": oid, "customer_id": cust["customer_id"],
            "order_status": status,
            "order_created_at": created_at.isoformat(),
            "payment_approved_at": approved.isoformat() if payment_ok else "",
            "estimated_delivery_at": est_delivery.isoformat(),
            "delivered_at": delivered_at.isoformat() if delivered_at else "",
        })
        items.extend(oi)

        if payment_ok:
            # some orders have MULTIPLE payment records (installments/methods)
            n_pay = 1 if rng.random() > 0.1 else 2
            remaining = gross
            for pi in range(n_pay):
                amt = round(remaining if pi == n_pay - 1 else remaining * rng.uniform(0.3, 0.7), 2)
                remaining -= amt
                payments.append({
                    "order_id": oid, "payment_sequential": pi + 1,
                    "payment_type": rng.choice(["credit_card", "boleto", "voucher"]),
                    "payment_value": amt,
                    "payment_approved_at": approved.isoformat()})

        # REFUNDS (SIMULATED TABLE): ~9% of paid orders refunded; refund date
        # frequently lands in JULY -> the core Finance-vs-Exec timing difference.
        if payment_ok and rng.random() < P["refund"]:
            full = rng.random() < 0.6
            refund_amt = gross if full else round(gross * rng.uniform(0.2, 0.8), 2)
            # a share of refunds processed AFTER the order's month closes
            if rng.random() < P["refund_late"]:
                refund_at = rand_dt(m_end, m_end + timedelta(days=20), rng)
            else:
                refund_at = rand_dt(approved, m_end, rng)
            refunds.append({
                "order_id": oid, "refund_amount": round(refund_amt, 2),
                "is_full_refund": 1 if full else 0,
                "refund_created_at": refund_at.isoformat(),
                "source": "SIMULATED"})  # explicitly labelled

        if delivered_at:
            deliveries.append({
                "order_id": oid, "delivered_at": delivered_at.isoformat(),
                "estimated_delivery_at": est_delivery.isoformat(),
                "is_on_time": 1 if delivered_at <= est_delivery else 0})

    # DUPLICATE ORDER records edge case (~0.2%)
    dupes = rng.sample(orders, max(1, len(orders) // 500))
    orders.extend([dict(d) for d in dupes])

    def write(name, rows, fields):
        with open(os.path.join(out_dir, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(f"  {name}: {len(rows)} rows")

    print(f"Writing synthetic tables ({args.scenario} scenario) to", os.path.abspath(out_dir))
    write("customers.csv", customers, ["customer_id", "customer_unique_id", "customer_state", "is_test_account"])
    write("orders.csv", orders, ["order_id", "customer_id", "order_status", "order_created_at",
                                  "payment_approved_at", "estimated_delivery_at", "delivered_at"])
    write("order_items.csv", items, ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"])
    write("payments.csv", payments, ["order_id", "payment_sequential", "payment_type", "payment_value", "payment_approved_at"])
    write("refunds.csv", refunds, ["order_id", "refund_amount", "is_full_refund", "refund_created_at", "source"])
    write("deliveries.csv", deliveries, ["order_id", "delivered_at", "estimated_delivery_at", "is_on_time"])
    write("products.csv", products, ["product_id", "category", "base_price"])
    write("sellers.csv", sellers, ["seller_id", "seller_state"])
    print("Done.")


if __name__ == "__main__":
    main()
