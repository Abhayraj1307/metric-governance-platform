# Executive Memo: Why our numbers disagreed — and the fix

**To:** Executive leadership · **From:** Analytics / Data Governance · **Re:** KPI single source of truth

## The situation
For June, three "net revenue" numbers ($4.8M / $5.0M / $4.6M) and two "completed order" counts
(91,200 / 95,700) were all circulating. None was wrong — each team used a different, reasonable,
but *unwritten* rule for the same word.

## What we found
Using a reproducible pipeline over the same data, we reproduced the competing versions and
**attributed 100% of the calculated gap** between the Finance and Executive net-revenue
definitions to four named business-rule differences (largest first, from the generated
decomposition):

- **Refund timing** — the largest driver; Finance deducts refunds in the refund month, while
  the Executive view never deducts them.
- **Unpaid created orders** — the Executive view counts orders that were created but never paid.
- **Test-account exclusion** — Finance excludes internal/test accounts; the Executive view includes them.
- **Date basis** — approval date vs creation date shifts orders across the month boundary.

Note both definitions exclude canceled orders, so cancellations are *not* a driver of this gap.
Completed orders differ separately because Operations counts *delivered* orders while Product
counts orders *created and not canceled* — a fulfilment question versus a demand question.

(This is attribution of the difference between two documented definitions on a synthetic dataset,
not a claim to have discovered a real-world root cause — see `governance/assumptions.md`.)

## What we recommend
1. **Adopt one canonical definition per metric** (documented in metric contracts), with a named
   business owner and approver. For net revenue: payment-approved basis, refunds deducted in the
   refund month.
2. **Keep the alternative views, clearly labelled** — teams still get their operational number,
   but the executive number is unambiguous.
3. **Freeze monthly numbers at close, correct late data through a logged restatement** (T+5).
4. **Alert leadership only on material divergence** (>1% or >$50k).

## What changes for you
Meetings discuss decisions, not whose spreadsheet is right. Every KPI has an owner, a version,
and a one-paragraph plain-language contract a non-technical manager can read and explain.

*All figures in the accompanying reconciliation report are produced by the implementation; we
have not invented any savings or projections.*
