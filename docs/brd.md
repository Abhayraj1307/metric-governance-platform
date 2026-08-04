# Business Requirements Document (BRD)

## 1. Background
A mid-sized e-commerce company runs Finance, Product, Operations, and Product teams that each
maintain separate reports. For June, net revenue was reported as $4.8M (Finance), $5.0M (Exec
dashboard), and $4.6M (analyst SQL); completed orders as 91,200 (Ops) vs 95,700 (Product).
Leadership has lost trust in dashboards and now hand-verifies every metric.

## 2. Problem statement
The same business term (e.g. "net revenue") carries different, unstated definitions across
teams. Meetings devolve into debates about numbers rather than decisions.

## 3. Objectives
Determine why competing reports differ; quantify each business-rule difference; establish
documented definitions; detect divergence over time; reduce manual reconciliation; increase
confidence in executive reporting; make future metric changes traceable.

## 4. Scope
**In scope:** five core metrics (gross revenue, net revenue, completed orders, active
customers, on-time delivery rate), each with ≥3 competing definitions; variance decomposition;
governance registry; dashboard. **Out of scope:** real-time streaming; changes to source systems.

## 5. Users
Primary: Finance/BI/RevOps/Product/Data analysts. Secondary: Finance Director, Head of
Operations, Product Manager, CFO, executive leadership.

## 6. Functional requirements
1. Compute multiple labelled definitions per metric.
2. Compute variance: absolute, %, record-count diff, affected customers, affected orders.
3. Decompose variance into named causes that sum to the total.
4. Drill from a variance down to underlying orders/customers.
5. Produce plain-language metric contracts.
6. Dashboard: values by version, variance by month, top causes, agreement status, versions,
   open issues, owners.
7. Change management: previous/new definition, requester, reason, approval & effective dates,
   expected impact.

## 7. Constraints
No objectively perfect definition (recommend by business use, not by size); historical
comparability on definition change; refund timing; late-arriving records; time zones.

## 8. Success measures
% of variance explained (target 100%); metrics with approved definitions (5); unresolved
reconciliation issues; repeatability; time to identify causes; DQ test coverage; manual steps
eliminated; dashboard usability. **No invented business savings — only implemented results.**

## 9. Acceptance criteria
See `docs/build_plan.md` acceptance-criteria mapping.
