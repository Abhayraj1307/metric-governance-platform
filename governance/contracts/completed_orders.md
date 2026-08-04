# Metric Contract: Completed Orders

**Plain-language definition.** The number of orders that were actually delivered to the
customer during the month.

**Business question it answers.** "How many orders did we successfully fulfil this month?"

- **Includes:** orders with status = delivered and a delivery timestamp inside the month.
- **Excludes:** canceled orders and orders with a missing delivery timestamp.
- **Returns:** a returned order still counts as completed (delivery happened); returns are
  tracked as a separate metric.
- **Grain / owner / approver:** calendar month · Head of Operations · Head of Operations.
- **Approved version:** `A_ops_delivered` (v1.2).

**Why not the alternatives?** The Product dashboard counted orders *created* and not canceled,
which includes orders that were never delivered — a larger, different number. That view answers
"how many orders were placed", not "how many were fulfilled".
