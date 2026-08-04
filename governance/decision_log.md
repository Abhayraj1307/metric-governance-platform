# Decision Log

Each entry records a governance decision, the options considered, the choice, and the rationale.
Status: `Approved` decisions are canonical; `Proposed` await sign-off.

| # | Decision | Options considered | Chosen | Rationale | Owner | Status |
|---|----------|--------------------|--------|-----------|-------|--------|
| D1 | Which date represents revenue recognition? | order-created / payment-approved / delivered | **Payment-approved** | Matches when cash is contractually earned; auditable against payment processor. | CFO | Approved |
| D2 | When are refunds deducted? | original purchase month / refund month / separate adjustment period | **Refund month** | Reflects the period the economic reversal occurred; avoids silently rewriting closed months every time a refund lands. | CFO | Approved |
| D3 | What qualifies as a completed order? | created-not-canceled / paid-not-canceled / delivered | **Delivered** | "Completed" to Operations means the customer received goods; delivered is the only status with physical fulfilment. | Head of Operations | Approved |
| D4 | What qualifies as an active customer? | any order created / paid order / delivered order | **Paid order (distinct unique customer)** | A created-but-unpaid order is not real activity; paid is the minimal commitment signal. | Product Manager | Approved |
| D5 | Do returned orders count as completed? | yes / no / separate returns metric | **Yes for completion, tracked separately for returns** | Delivery did happen; returns are a distinct quality metric, not a completion reversal. | Head of Operations | Approved |
| D6 | How long do reports stay open for late data? | continuously updated / frozen at month-end / controlled restatement | **Frozen at month-end + T+5 controlled restatement** | Gives stakeholders a stable number for meetings while still correcting material late arrivals through a logged process. | CFO | Approved |
| D7 | Restate history after a definition change? | restate all / preserve old / show both | **Show both (old + new) with a restatement flag** | Preserves comparability of historical reports while making the new definition visible; avoids surprise breaks. | CFO | Approved |
| D8 | What variance is material enough to alert leadership? | any / >1% or >$50k / >5% | **>1% OR >$50,000 absolute, whichever is smaller** | Balances noise against catching real divergence early. | CFO | Approved |
| D9 | Who approves a metric definition? | any analyst / metric business owner / CFO for financial metrics | **Business owner proposes, named approver signs off (CFO for financial metrics)** | Clear accountability; recorded in metric_change_log. | CFO | Approved |
| D10 | How are conflicting stakeholder needs resolved? | one team wins / one canon + labelled alternates | **One approved canon per metric, alternates retained and labelled** | No definition is objectively perfect; teams keep their view but the executive number is unambiguous. | Governance Council | Approved |
| D11 | Time-zone rule for month-boundary orders | UTC / store-local / customer-local | **Store-local (America/Sao_Paulo)** | Matches how Finance closes the books; consistent single rule prevents a transaction falling into two months. | Finance Director | Approved |
