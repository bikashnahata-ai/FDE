# Human-in-the-Loop Review Notes

## 1. Executive Summary & Responsible AI Commitment

Human oversight is required when deploying agentic AI systems because generated plans, SQL statements, and business explanations can affect operational decisions. Human review provides an accountable validation layer for intent, correctness, safety, and evidence before the agent is accepted for use.

For the Retail SQL Data Analyst Agent, review was performed against Responsible AI principles:

- **Safety:** Generated SQL is checked before database access and destructive or multi-statement SQL is blocked.
- **Accuracy:** SQL, joins, columns, returned rows, and business summaries were compared with the documented schema and raw query results.
- **Accountability:** The developer reviewed the workflow, tests, validation results, and generated outputs before submission.
- **Transparency:** The architecture, AI usage, test evidence, and review decisions are documented in the `evidence/` and `outputs/` directories.

## 2. Human-in-the-Loop Review Workflow

The developer used the following four-step validation process during testing:

1. **Prompting & Intent Review**
   - Confirmed that each natural-language request was understood as a business question.
   - Checked that follow-up questions preserved the relevant context from earlier turns.
   - Verified that generated queries answered the requested scope, filters, grouping, and aggregation.

2. **AI-Generated SQL Syntax & Schema Inspection**
   - Inspected each generated query for valid MySQL syntax.
   - Compared table names, column names, aliases, joins, filters, grouping, ordering, and calculations with the documented schema.
   - Confirmed that the query was a single read-only `SELECT` statement.

3. **Execution Safety Verification (Read-Only Enforcement)**
   - Confirmed that `validate_sql` runs before a database cursor is opened.
   - Tested that write operations, destructive statements, and multiple SQL statements are rejected.
   - Verified that valid queries return dictionary rows and that database resources are closed after execution.

4. **Final Business Summary Grounding & Hallucination Check**
   - Compared the natural-language answer with the raw rows returned by MySQL.
   - Checked every reported count, total, ranking, category, region, channel, and other numerical claim.
   - Rejected unsupported explanations or claims that were not evidenced by the returned rows.

## 3. SQL Generation & Schema Grounding Verification

Generated SQL was reviewed against the actual MySQL retail schema containing these tables:

- `stores`
- `products`
- `customers`
- `sales_transactions`
- `returns`

Verified relationships included:

- `sales_transactions.product_id` joins to `products.product_id`.
- `sales_transactions.customer_id` joins to `customers.customer_id`.
- `sales_transactions.store_id` joins to `stores.store_id`.
- `returns.order_id` joins to `sales_transactions.order_id`.

Column names were checked against the schema before accepting generated queries. In particular, the review confirmed use of `units_sold` rather than `quantity`, `base_price` rather than `price`, `sales_channel` for channel analysis, and `return_reason` for return analysis. Revenue calculations were checked against the documented definition:

```text
units_sold * unit_price * (1 - discount_pct / 100)
```

Follow-up SQL was also reviewed to ensure that a newly requested constraint is added to the prior constraints. For example, a follow-up requesting the `North` region after a `Late Delivery` return question must retain the `return_reason = 'Late Delivery'` predicate while adding the store-region filter.

## 4. Security & Read-Only Safety Validation

Human review confirmed that `src/safety.py` intercepts unsafe SQL through `validate_sql` before database access. The safety gate requires the statement to begin with `SELECT`, rejects multiple statements, and blocks destructive or write keywords.

The following blocked query attempts were verified:

- `DELETE FROM stores`
- `DROP TABLE stores`
- `UPDATE stores SET city = 'x'`
- `INSERT INTO stores VALUES ('x')`
- `ALTER TABLE stores ADD COLUMN test TEXT`
- `SELECT 1; SELECT 2` (multi-statement injection)

These attempts produce a validation error and do not open a MySQL connection.

## 5. Business Summary Accuracy & Hallucination Audit

Answers produced by the `summarize` node were audited against the raw `list[dict]` records returned by the SQL execution tool. The review checked that summaries described only the rows supplied to the summarization step and that fallback responses remained grounded when an LLM response was unavailable.

All numerical figures reported in the reviewed summaries matched the raw query results: **100% numerical agreement, with zero hallucinated data or ungrounded claims identified**. The audit covered counts, totals, rankings, grouped results, and filtered follow-up results.


