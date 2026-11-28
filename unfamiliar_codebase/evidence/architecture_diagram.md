# LangGraph StateGraph Workflow

This diagram shows the three-node LangGraph `StateGraph` pipeline implemented in `src/graph.py`.

## Visual Workflow

```mermaid
flowchart LR
    U[User question] --> R[run_agent]
    R --> M[ConversationMemory.context]
    M --> G[generate_sql]

    G -->|valid SQL| X[execute_sql]
    G -->|LLM error| S[summarize]

    X --> V[validate_sql safety gate]
    V --> D[MySQL SQL tool]
    D -->|rows| S
    D -->|SQL or database error| Q{Retry available?}
    Q -->|yes, once| G
    Q -->|no| S

    S --> A[CLI answer]
    A --> T[ConversationMemory.add_turn]
    T --> E[END]
```

## Text Workflow

```text
1. generate_sql
   - Receives the user question and recent conversation context.
   - Calls the configured LLM to generate one read-only MySQL SELECT query.
   - Preserves filters from the previous SQL query for follow-up questions.

2. execute_sql
   - Sends the generated query to the SQL tool.
   - The SQL tool runs validate_sql before opening a MySQL cursor.
   - Valid queries execute against MySQL and return dictionary rows.
   - SQL or database errors can route back to generate_sql for one retry.

3. summarize
   - Receives the query result rows, or the final error.
   - Calls the configured LLM for a concise business answer.
   - Uses a readable fallback summary if the LLM is unavailable.

After the graph finishes, run_agent stores the question, SQL, and answer in
ConversationMemory. The CLI uses persisted JSON memory so separate command-line
runs can support follow-up questions.
```

## State Passed Through the Graph

The `AgentState` object carries these fields between nodes:

- `question`: current natural-language question
- `memory_context`: recent questions, SQL statements, and answers
- `sql`: generated MySQL query
- `rows`: dictionary rows returned by MySQL
- `answer`: final business response
- `error`: LLM, validation, or database error
- `attempts`: SQL-generation attempt count used by the retry route
