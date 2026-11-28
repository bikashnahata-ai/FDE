import re
from typing import TypedDict

from langgraph.graph import END, StateGraph

from .llm_client import call_llm
from .memory import ConversationMemory
from .safety import validate_request_intent
from .sql_tools import execute_sql_query


SCHEMA_CONTEXT = """MySQL database retail_agent_assignment:
stores(store_id PK, store_name, region, city, store_type)
products(product_id PK, product_name, category, sub_category, base_price)
customers(customer_id PK, customer_segment, signup_date, preferred_channel, city)
sales_transactions(order_id PK, order_date, store_id FK, product_id FK, customer_id FK, sales_channel, units_sold, unit_price, discount_pct, payment_status, delivery_status)
returns(return_id PK, order_id FK, return_date, return_reason)
Relationships: sales_transactions.store_id -> stores.store_id; sales_transactions.product_id -> products.product_id; sales_transactions.customer_id -> customers.customer_id; returns.order_id -> sales_transactions.order_id."""


class AgentState(TypedDict, total=False):
    question: str
    sql: str
    rows: list[dict]
    answer: str
    error: str
    attempts: int
    memory_context: str


def _is_provenance_question(question: str) -> bool:
    return bool(
        re.search(
            r"\b(what|which)\s+(data|tables?|fields?)\b|\bdata\s+did\s+you\s+use\b",
            question,
            flags=re.IGNORECASE,
        )
    )


def _extract_sql(text: str) -> str:
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    return (match.group(1) if match else text).strip().rstrip(";")


def _latest_sql(memory_context: str) -> str:
    matches = re.findall(r"(?:^|\n)SQL:\s*(.*?)(?=\nA:|$)", memory_context, flags=re.IGNORECASE | re.DOTALL)
    return matches[-1].strip() if matches else ""


def _describe_sql_sources(sql: str) -> str:
    table_matches = re.findall(r"\b(?:FROM|JOIN)\s+`?([A-Za-z_]\w*)`?", sql, flags=re.IGNORECASE)
    tables = list(dict.fromkeys(table_matches))
    reserved = {"WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "ON", "GROUP", "ORDER", "HAVING", "LIMIT"}
    aliases = {}
    for table in tables:
        alias_match = re.search(
            rf"\b{re.escape(table)}\b\s+(?:AS\s+)?([A-Za-z_]\w+)",
            sql,
            flags=re.IGNORECASE,
        )
        if alias_match and alias_match.group(1).upper() not in reserved:
            aliases[alias_match.group(1)] = table
            aliases[alias_match.group(1).lower()] = table
    field_matches = re.findall(r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)\b", sql)
    column_tables = {
        "category": "products",
        "units_sold": "sales_transactions",
        "unit_price": "sales_transactions",
        "discount_pct": "sales_transactions",
        "return_id": "returns",
        "return_reason": "returns",
    }
    fields = list(
        dict.fromkeys(
            f"{aliases.get(alias, aliases.get(alias.lower(), column_tables.get(column, alias)))}.{column}"
            for alias, column in field_matches
        )
    )
    if not tables:
        return "I could not identify a previous SQL query in the conversation memory."
    field_text = ", ".join(fields) if fields else "No qualified fields were identified."
    return (
        "The previous answer used:\n"
        f"- Tables: {', '.join(tables)}\n"
        f"- Fields referenced: {field_text}\n"
        f"- SQL: {sql}"
    )


def _where_clause(sql: str) -> str:
    match = re.search(
        r"\bWHERE\s+(.*?)(?=\bGROUP\s+BY\b|\bORDER\s+BY\b|\bHAVING\b|\bLIMIT\b|\bUNION\b|$)",
        sql,
        flags=re.IGNORECASE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


def _preserve_previous_filters(sql: str, memory_context: str) -> str:
    previous_filter = _where_clause(_latest_sql(memory_context))
    if not previous_filter:
        return sql

    if previous_filter.casefold() in sql.casefold():
        return sql

    where_match = re.search(r"\bWHERE\b", sql, flags=re.IGNORECASE)
    if where_match:
        return (
            sql[: where_match.end()]
            + " ("
            + previous_filter
            + ") AND ("
            + sql[where_match.end() :].strip()
            + ")"
        )

    insert_match = re.search(
        r"\b(GROUP\s+BY|ORDER\s+BY|HAVING|LIMIT|UNION)\b",
        sql,
        flags=re.IGNORECASE,
    )
    if insert_match:
        return (
            sql[: insert_match.start()].rstrip()
            + " WHERE "
            + previous_filter
            + " "
            + sql[insert_match.start() :].lstrip()
        )
    return f"{sql} WHERE {previous_filter}"


def generate_sql(state: AgentState) -> dict:
    attempts = state.get("attempts", 0) + 1
    try:
        validate_request_intent(state["question"])
    except ValueError as error:
        return {"error": str(error), "attempts": attempts}
    prompt = f"""Generate one MySQL SELECT query for this question: {state['question']}
Use the previous conversation when the question refers to earlier results.
For a follow-up question, start from the most recent SQL query and preserve every
existing table relationship, filter, and aggregation unless the user explicitly
asks to remove or change it. Add the new constraint to the existing constraints;
do not replace an earlier WHERE condition with the new one. For example, if the
previous query filters category = 'Groceries' and the follow-up asks for the
Online channel, the new query must filter both category = 'Groceries' and
sales_channel = 'Online'.
Previous conversation:
{state.get('memory_context', 'No previous conversation.')}
Return only SQL, without markdown or explanation.
Use only the documented tables and columns. Use joins and aggregations when needed.
Revenue is units_sold * unit_price * (1 - discount_pct / 100).
{SCHEMA_CONTEXT}"""
    result = call_llm(prompt, "You generate safe, read-only MySQL queries.")
    if result.startswith("Error:"):
        return {"error": result, "attempts": attempts}
    sql = _preserve_previous_filters(_extract_sql(result), state.get("memory_context", ""))
    return {"sql": sql, "error": "", "attempts": attempts}


def execute_sql(state: AgentState) -> dict:
    if state.get("error"):
        return {"rows": [], "error": state["error"]}
    if state.get("sql", "").lstrip().lower().startswith("error"):
        return {"rows": [], "error": state["sql"]}
    result = execute_sql_query(state.get("sql", ""))
    if isinstance(result, dict) and "error" in result:
        return {"rows": [], "error": result["error"]}
    return {"rows": result, "error": ""}


def _fallback_summary(state: AgentState) -> str:
    rows = state.get("rows", [])
    if not rows:
        return "No matching records were found."
    return f"Found {len(rows)} result row(s). The first result is: {rows[0]}"


def summarize(state: AgentState) -> dict:
    if state.get("error"):
        return {"answer": f"Unable to answer the question: {state['error']}"}
    prompt = f"Question: {state['question']}\nSQL: {state.get('sql', '')}\nRows: {state.get('rows', [])}\nGive a concise business answer grounded only in these rows."
    result = call_llm(prompt, "You summarize SQL results accurately and concisely.")
    return {"answer": _fallback_summary(state) if result.startswith("Error:") else result}


def run_agent(question: str, memory: ConversationMemory | None = None) -> dict:
    """Run one question and update optional conversation memory."""
    memory = memory or ConversationMemory()
    memory_context = memory.context()
    if _is_provenance_question(question):
        previous_sql = _latest_sql(memory_context)
        result = {
            "sql": previous_sql,
            "rows": [],
            "answer": _describe_sql_sources(previous_sql),
            "error": "",
        }
    else:
        result = graph.invoke({"question": question, "memory_context": memory_context, "attempts": 0})
    memory.add_turn(question, result.get("sql", ""), result.get("answer", ""))
    return result


def route_after_execute(state: AgentState) -> str:
    if state.get("error") and state.get("attempts", 0) < 2:
        return "generate_sql"
    return "summarize"


def route_after_generate(state: AgentState) -> str:
    return "summarize" if state.get("error") else "execute_sql"


workflow = StateGraph(AgentState)
workflow.add_node("generate_sql", generate_sql)
workflow.add_node("execute_sql", execute_sql)
workflow.add_node("summarize", summarize)
workflow.set_entry_point("generate_sql")
workflow.add_conditional_edges("generate_sql", route_after_generate, {"execute_sql": "execute_sql", "summarize": "summarize"})
workflow.add_conditional_edges("execute_sql", route_after_execute, {"generate_sql": "generate_sql", "summarize": "summarize"})
workflow.add_edge("summarize", END)
graph = workflow.compile()
