# Metric Reconciliation & KPI Governance — Project Status Report

**Prepared for:** Executive Leadership & Analytics Stakeholders
**Prepared by:** Data & Analytics Engineering
**Engagement:** KPI Reconciliation and Governance
**Reporting window used in this build:** April–June 2026 (synthetic demonstration data)
**Status:** Phase 1 complete — working prototype
**Release:** v0.1.0 · **Latest run:** 15 tests passed · reconciliation 100% · dbt 69/69 · parity 15/15
**Evidence:** every claim below traces to `evidence/` and `DELIVERABLE_INDEX.md` (Appendix A)

---

## 1. Executive summary

Your teams were reporting different values for the same KPIs — three figures for "net revenue"
and two for "completed orders" — because each team applied its own unwritten definition. This
erodes trust in dashboards and turns leadership meetings into debates about whose number is right.

We have delivered a working prototype that makes those definitions explicit, computes each
competing version side by side, and explains the gap between them **down to the individual order**.
For the sample month, we attribute **100% of the calculated difference** between the Finance and
Executive net-revenue definitions to four named business rules — with the exact orders behind each.

The outcome is a defensible **single approved definition per KPI**, a documented reason for the
choice, and a repeatable process that flags when reports start to disagree again.

---

## 2. The business problem

The same term means different things to different teams. For "net revenue" alone:

- **Finance** recognises revenue when payment is approved and deducts refunds in the refund month.
- **The Executive dashboard** counts orders when they are created and never deducts refunds.
- **An analyst's view** counts only delivered orders.

All three are individually reasonable. The problem is that they are all labelled "net revenue,"
so the numbers cannot be compared and no one can say which is correct.

---

## 3. What we delivered

| Deliverable | Description |
|-------------|-------------|
| **Metric registry & contracts** | One approved definition per KPI, in plain language a non-technical manager can read, plus a machine-readable registry with owners, approvers, and materiality thresholds. |
| **Competing-definition engine** | Five KPIs, each implemented in three competing definitions (15 total): net revenue, gross revenue, completed orders, active customers, on-time delivery rate. |
| **Variance decomposition** | For any two definitions, the dollar gap broken into named causes (refund timing, unpaid orders, test accounts, date basis…) that sum exactly to the total. |
| **Record-level evidence** | Every dollar of variance traces to the specific orders that caused it. |
| **Governance dashboard** | Five pages — executive confidence, definition comparison, variance decomposition, record drill-down, and governance (owners, versions, change history). |
| **Agreement monitoring** | Month-by-month status (Agree / Disagree) driven by per-KPI materiality policy, with an auto-generated issue list. |
| **Documentation set** | Business requirements, data dictionary, decision log, assumptions, known limitations, and this report. |

---

## 4. Headline findings (sample month — June)

Net revenue under the two most-cited definitions:

| Definition | Value |
|------------|------:|
| Finance (approved canonical) | **$22.53M** |
| Executive dashboard | **$25.89M** |
| Gap | **−$3.36M (−13.0%)** |

The gap is **fully explained** by four business-rule differences:

| Cause | Contribution | Orders |
|-------|-------------:|-------:|
| Refund timing (Finance deducts refunds; Exec does not) | −$1.59M | 1,565 |
| Unpaid created orders (counted by Exec, not Finance) | −$1.31M | 1,031 |
| Test-account exclusion (Finance excludes; Exec includes) | −$0.32M | 247 |
| Creation-vs-approval date timing | −$0.13M | 998 |
| **Total explained** | **−$3.36M** | |

The disagreement is **systematic** — present in all three months tested — not random noise, which
confirms it is a definition problem, not a data error.

*(Figures are produced by the implementation on synthetic data; no numbers are estimated or
invented. See "Scope & limitations" for what this does and does not claim.)*

---

## 5. Our recommendation

1. **Adopt one canonical definition per KPI.** For net revenue: payment-approved basis, exclude
   canceled orders, test accounts and failed payments, and deduct refunds in the refund month.
2. **Keep the alternative views, clearly labelled**, so each team still gets its operational number
   while the executive number is unambiguous.
3. **Freeze monthly numbers at close**, correcting late data through a logged restatement (T+5).
4. **Alert leadership only on material divergence**, using thresholds set per KPI.

---

## 6. How we assure quality (with evidence)

Each control below names the artifact that proves it — see Appendix A.

- **Two independent engines, tested for agreement.** Every KPI is computed in a governed dbt
  model and in an independent Python engine; the latest run reported **15 of 15** versions
  matching to the cent (`evidence/parity_report.txt`).
- **Contract = code.** Automated dbt tests fail the build if the implementation drifts from the
  approved definition — e.g. the population guard that fails if a test account or canceled order
  enters net revenue (`evidence/dbt_build.txt`).
- **Deterministic tests.** A hand-calculated dataset pins the exact expected value of every KPI, so
  a reviewer can check the maths by hand (`evidence/test_report.txt`, 15 passed).
- **Materiality that discriminates.** The engine flags a 2.4% active-customer gap and correctly
  ignores a 1.4% on-time gap under its per-metric thresholds
  (`evidence/materiality_demonstration.md`) — it is not merely catching an obvious break.
- **Continuous integration.** The full pipeline runs on every change (`.github/workflows/ci.yml`).

## Appendix A — execution evidence

The `evidence/` folder and `DELIVERABLE_INDEX.md` contain the reproducible proof: test report,
dbt build output, parity report, generated reconciliation outputs, the materiality demonstration,
a second (governed) scenario, dashboard screenshots (`docs/screenshots/`), the architecture
diagram (`docs/architecture.png`), and a build manifest (environment, versions, row counts, date).
Reproduce with `make all`.

---

## 7. Scope & limitations (stated plainly)

This is a **working prototype on synthetic data**, not yet a production system. Deliberately out of
scope for Phase 1: user authentication and access control, a persisted issue/approval workflow
(assign, comment, resolve, audit trail), data-catalog/lineage integration, and automated
close-period snapshots. Revenue is derived from order line items and is not yet reconciled against
the payments ledger. "100% explained" means we attribute the difference between two documented
definitions — it is not a claim to have diagnosed a real-world production incident. Full detail is
in `docs/known_limitations.md` and `governance/assumptions.md`.

We call these out on purpose: a governance project loses credibility the moment its own documents
overstate what it does.

---

## 8. Recommended next steps

**Phase 2 — trust & finance-grade accuracy**
- Reconcile order-item revenue against the payments ledger and expose the difference.
- Consolidate calculation onto the governed models as the single engine.
- Extend deterministic tests and add a data-quality suite.

**Phase 3 — governance workflow**
- Persisted reconciliation issues with assignment, resolution, and audit history.
- A definition-change approval workflow (propose → impact → approve → effective date).
- Authentication, role-based access, and notifications.

**Portfolio / handover polish**
- Dashboard screenshots and a short recorded walkthrough.
- Connect the real transactional dataset in place of the synthetic generator.

---

## 9. Summary

We took a real, expensive problem — KPIs that don't agree — and delivered a prototype that makes
every definition explicit, quantifies the disagreement to the dollar, traces it to individual
orders, and recommends a defensible single source of truth. The engineering is verified
end-to-end and the claims are scoped honestly. Phases 2 and 3 turn this prototype into a
production governance capability.
