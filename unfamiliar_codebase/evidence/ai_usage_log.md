# AI Usage Log

## Scope

AI assistance was used to inspect the provided synthetic retail schema, implement the LangGraph workflow, write safety and database helpers, and create tests and documentation.

## Human review performed

- Reviewed the SQL schema and foreign-key order.
- Verified CSV loading against MySQL row counts.
- Reviewed generated SQL safety behavior and blocked destructive statements.
- Ran mocked agent tests and live read-only MySQL checks.
- Confirmed that API credentials remain in local environment configuration and are not copied into project artifacts.
