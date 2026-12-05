import os
import time
import pandas as pd
import streamlit as st
from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config
from databricks.sdk.service.sql import StatementParameterListItem, StatementState

st.set_page_config(page_title="Retail Market Performance & Genie App", layout="wide")

CATALOG = os.environ.get("CATALOG_NAME", "main")
SCHEMA = os.environ.get("SCHEMA_NAME", "default")
WAREHOUSE_ID = os.environ.get("SQL_WAREHOUSE_ID", "")
GENIE_SPACE_ID = os.environ.get("GENIE_SPACE_ID", "")
SERVING_ENDPOINT = os.environ.get("MODEL_SERVING_ENDPOINT", "")


@st.cache_resource
def get_workspace_client() -> WorkspaceClient:
    """Authenticate using Databricks Apps environment credentials (no hardcoded secrets)."""
    cfg = Config()
    return WorkspaceClient(config=cfg)


def run_sql_query(
    sql: str, parameters: list[StatementParameterListItem] | None = None
) -> pd.DataFrame:
    """Execute a SQL statement against the configured SQL Warehouse."""
    if not WAREHOUSE_ID:
        raise ValueError("SQL_WAREHOUSE_ID environment variable is not set.")
    w = get_workspace_client()
    res = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        statement=sql,
        wait_timeout="30s",
        parameters=parameters,
    )
    deadline = time.monotonic() + 120
    while True:
        if not res.status:
            raise RuntimeError("SQL statement returned no status.")
        if res.status.state not in {StatementState.PENDING, StatementState.RUNNING}:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"SQL statement {res.statement_id} did not finish within 120 seconds."
            )
        if not res.statement_id:
            raise RuntimeError("SQL statement is still running but has no statement ID.")
        time.sleep(2)
        res = w.statement_execution.get_statement(statement_id=res.statement_id)

    if res.status.state != StatementState.SUCCEEDED:
        err_msg = (
            res.status.error.message
            if res.status.error and res.status.error.message
            else f"SQL statement ended in state {res.status.state} (ID: {res.statement_id})."
        )
        raise RuntimeError(err_msg)

    cols = [c.name for c in (res.manifest.schema.columns if res.manifest and res.manifest.schema else [])]
    rows = res.result.data_array if res.result and res.result.data_array else []
    return pd.DataFrame(rows, columns=cols)


def ask_genie(question: str, conversation_id: str | None = None, timeout_sec: int = 60) -> tuple[str | None, str, str | None, pd.DataFrame | None]:
    """Start or continue a Genie conversation, returning (conversation_id, answer_text, generated_sql, result_df)."""
    if not GENIE_SPACE_ID:
        raise ValueError("GENIE_SPACE_ID environment variable is not set.")
    w = get_workspace_client()

    if conversation_id is None:
        start_resp = w.api_client.do(
            "POST",
            f"/api/2.0/genie/spaces/{GENIE_SPACE_ID}/start-conversation",
            body={"content": question},
        )
        conv_id = start_resp.get("conversation_id")
        msg_id = (start_resp.get("message") or {}).get("id") or start_resp.get("message_id")
    else:
        conv_id = conversation_id
        msg_resp = w.api_client.do(
            "POST",
            f"/api/2.0/genie/spaces/{GENIE_SPACE_ID}/conversations/{conv_id}/messages",
            body={"content": question},
        )
        msg_id = msg_resp.get("id") or msg_resp.get("message_id")

    deadline = time.time() + timeout_sec
    msg = {}
    while time.time() < deadline:
        msg = w.api_client.do(
            "GET",
            f"/api/2.0/genie/spaces/{GENIE_SPACE_ID}/conversations/{conv_id}/messages/{msg_id}",
        )
        status = msg.get("status")
        if status in {"COMPLETED", "FAILED", "CANCELLED"}:
            break
        time.sleep(2)

    if msg.get("status") != "COMPLETED":
        raise RuntimeError(f"Genie message ended with status: {msg.get('status', 'TIMEOUT')}")

    answer_parts = []
    generated_sql = None
    result_df = None

    if msg.get("content"):
        answer_parts.append(msg["content"])

    for att in msg.get("attachments", []):
        if att.get("text") and att["text"].get("content"):
            answer_parts.append(att["text"]["content"])
        query_obj = att.get("query") or {}
        if query_obj.get("query"):
            generated_sql = query_obj["query"]
        att_id = att.get("attachment_id")
        if generated_sql and att_id:
            try:
                qres = w.api_client.do(
                    "GET",
                    f"/api/2.0/genie/spaces/{GENIE_SPACE_ID}/conversations/{conv_id}/messages/{msg_id}/query-result/{att_id}",
                )
                stmt = qres.get("statement_response") or {}
                q_cols = [
                    c.get("name")
                    for c in ((stmt.get("manifest") or {}).get("schema") or {}).get("columns", [])
                ]
                q_rows = ((stmt.get("result") or {}).get("data_array")) or []
                if q_cols:
                    result_df = pd.DataFrame(q_rows, columns=q_cols)
            except Exception:
                pass

    answer_text = "\n\n".join(answer_parts).strip() or "Query completed."
    return conv_id, answer_text, generated_sql, result_df


def call_model_serving(prompt: str) -> str:
    """Call a Databricks Model Serving endpoint with graceful error/timeout handling."""
    if not SERVING_ENDPOINT:
        return "Model Serving is not configured (`MODEL_SERVING_ENDPOINT` is empty). Set it in `app.yaml` to enable this tab."
    try:
        w = get_workspace_client()
        resp = w.api_client.do(
            "POST",
            f"/serving-endpoints/{SERVING_ENDPOINT}/invocations",
            body={"messages": [{"role": "user", "content": prompt}], "max_tokens": 2048},
        )
        choices = resp.get("choices") or []
        if not choices:
            raise RuntimeError("The endpoint returned no chat choices.")
        content = (choices[0].get("message") or {}).get("content")
        if isinstance(content, str) and content.strip():
            return content
        if isinstance(content, list):
            text = "\n".join(
                item["text"]
                for item in content
                if isinstance(item, dict)
                and item.get("type") == "text"
                and isinstance(item.get("text"), str)
                and item["text"].strip()
            )
            if text:
                return text
        raise RuntimeError("The endpoint returned no text answer; try a shorter prompt.")
    except TimeoutError:
        return "Request timed out while waiting for the model-serving endpoint. Please try again or check endpoint scale-to-zero status."
    except Exception as exc:
        return f"Unable to get a response from serving endpoint `{SERVING_ENDPOINT}`: {exc}"


# --- Header & Identity Banner (Scenario 1 & 4) ---
st.title("Retail Market Performance & Genie Assistant")

try:
    current_user = run_sql_query("SELECT CURRENT_USER() AS active_user, CURRENT_METASTORE() AS metastore").to_dict(orient="records")[0]
    st.caption(f"Authenticated Identity: **{current_user.get('active_user', 'Unknown')}** | Catalog/Schema: `{CATALOG}.{SCHEMA}`")
except Exception as e:
    st.warning(f"Could not resolve active SQL identity yet: {e}")

# --- Sidebar Filters & Incremental Controls (Scenario 5) ---
st.sidebar.header("Filters & Export")
selected_regions = st.sidebar.multiselect("Region (Market)", ["North", "South", "East", "West", "Central"], default=[])
try:
    cities = run_sql_query(
        f"SELECT DISTINCT city FROM {CATALOG}.{SCHEMA}.store_master "
        "WHERE city IS NOT NULL AND city <> '' ORDER BY city"
    )["city"].tolist()
    selected_cities = st.sidebar.multiselect("City", cities, default=[])
except Exception as exc:
    st.sidebar.error(f"Could not load cities: {exc}")
    selected_cities = st.sidebar.multiselect("City", [], disabled=True)
selected_formats = st.sidebar.multiselect("Store Format", ["High Street", "Mall", "Neighborhood", "Outlet"], default=[])
selected_categories = st.sidebar.multiselect(
    "Product Category",
    ["Grocery", "Apparel", "Electronics", "Home", "Beauty", "Sports"],
    default=[],
)

tab1, tab2, tab3 = st.tabs(
    ["SQL Explorer & Chart", "Genie Conversational UI", "Model Serving"]
)

# --- Tab 1: Governed SQL Query, Chart & CSV Export ---
with tab1:
    where_clauses = [
        "COALESCE(TRY_TO_DATE(CAST(f.week_start_date AS STRING), 'yyyy-MM-dd'), TRY_TO_DATE(CAST(f.week_start_date AS STRING), 'dd-MM-yyyy'), TRY_TO_DATE(CAST(f.week_start_date AS STRING))) IS NOT NULL"
    ]
    parameters = []
    if selected_regions:
        quoted = ", ".join(f"'{r}'" for r in selected_regions)
        where_clauses.append(f"s.region IN ({quoted})")
    if selected_cities:
        markers = []
        for index, city in enumerate(selected_cities):
            name = f"city_{index}"
            markers.append(f":{name}")
            parameters.append(StatementParameterListItem(name=name, value=city, type="STRING"))
        where_clauses.append(f"s.city IN ({', '.join(markers)})")
    if selected_formats:
        quoted = ", ".join(f"'{fmt}'" for fmt in selected_formats)
        where_clauses.append(f"s.store_format IN ({quoted})")
    if selected_categories:
        quoted = ", ".join(f"'{cat}'" for cat in selected_categories)
        where_clauses.append(f"f.product_category IN ({quoted})")

    sql_query = f"""
    SELECT
      s.region AS market,
      s.store_format,
      f.product_category,
      COUNT(DISTINCT s.store_id) AS store_count,
      ROUND(SUM(TRY_CAST(f.net_sales AS DOUBLE)), 2) AS total_net_sales,
      SUM(TRY_CAST(f.units_sold AS BIGINT)) AS total_units_sold,
      SUM(CASE WHEN TRY_CAST(f.stockouts AS INT) >= 0 THEN TRY_CAST(f.stockouts AS INT) ELSE 0 END) AS valid_stockouts
    FROM {CATALOG}.{SCHEMA}.retail_weekly_sales f
    JOIN {CATALOG}.{SCHEMA}.store_master s
      ON f.store_id = s.store_id
    WHERE {" AND ".join(where_clauses)}
    GROUP BY s.region, s.store_format, f.product_category
    ORDER BY total_net_sales DESC
    """

    try:
        df = run_sql_query(sql_query, parameters=parameters)
        if not df.empty:
            df["total_net_sales"] = pd.to_numeric(df["total_net_sales"], errors="coerce").fillna(0.0)
            df["total_units_sold"] = pd.to_numeric(df["total_units_sold"], errors="coerce").fillna(0)
            df["store_count"] = pd.to_numeric(df["store_count"], errors="coerce").fillna(0)

            c1, c2, c3 = st.columns(3)
            c1.metric("Total Net Sales", f"${df['total_net_sales'].sum():,.2f}")
            c2.metric("Total Units Sold", f"{int(df['total_units_sold'].sum()):,}")
            c3.metric("Distinct Stores (in slice)", f"{int(df['store_count'].max()):,}")

            st.subheader("Net Sales by Market")
            by_market = df.groupby("market", as_index=False)["total_net_sales"].sum().sort_values("total_net_sales", ascending=False)
            st.bar_chart(by_market.set_index("market")["total_net_sales"])

            st.subheader("Net Sales by Product Category")
            by_category = df.groupby("product_category", as_index=False)["total_net_sales"].sum().sort_values("total_net_sales", ascending=False)
            st.bar_chart(by_category.set_index("product_category")["total_net_sales"])

            st.subheader("Query Results")
            st.dataframe(df, use_container_width=True)

            st.download_button(
                label="Download Filtered CSV",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name="retail_market_performance.csv",
                mime="text/csv",
            )
        else:
            st.info("No rows returned for the current filters or your Unity Catalog permissions.")
    except Exception as exc:
        st.error(f"Query failed: {exc}")

def render_genie_tab():
    if "genie_conversation_id" not in st.session_state:
        st.session_state.genie_conversation_id = None
    if "genie_history" not in st.session_state:
        st.session_state.genie_history = []

    col_a, col_b = st.columns([4, 1])
    with col_b:
        if st.button("New Thread"):
            st.session_state.genie_conversation_id = None
            st.session_state.genie_history = []
            st.rerun()

    for turn in st.session_state.genie_history:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            st.write(turn["answer"])
            if turn.get("sql"):
                with st.expander("Generated SQL"):
                    st.code(turn["sql"], language="sql")
            if turn.get("data") is not None and not turn["data"].empty:
                st.dataframe(turn["data"], use_container_width=True)

    user_q = st.chat_input("Ask a question about markets, stores, net sales, units, or stockouts...")
    if user_q:
        with st.chat_message("user"):
            st.write(user_q)
        with st.chat_message("assistant"):
            with st.spinner("Querying Genie..."):
                try:
                    conv_id, answer, gen_sql, res_df = ask_genie(
                        user_q,
                        conversation_id=st.session_state.genie_conversation_id,
                    )
                    st.session_state.genie_conversation_id = conv_id
                    st.session_state.genie_history.append({
                        "question": user_q,
                        "answer": answer,
                        "sql": gen_sql,
                        "data": res_df,
                    })
                    st.write(answer)
                    if gen_sql:
                        with st.expander("Generated SQL"):
                            st.code(gen_sql, language="sql")
                    if res_df is not None and not res_df.empty:
                        st.dataframe(res_df, use_container_width=True)
                except Exception as exc:
                    st.error(f"Genie request failed: {exc}")

def render_model_serving_tab():
    st.write("Send a prompt to your configured Databricks Model Serving endpoint (with timeout and error handling).")
    serving_prompt = st.text_area(
        "Prompt",
        value="Summarize key takeaways for retail store performance across North, South, East, West, and Central regions.",
    )
    if st.button("Invoke Model Serving"):
        with st.spinner("Calling serving endpoint..."):
            response_text = call_model_serving(serving_prompt)
        st.info(response_text)


with tab2:
    render_genie_tab()
with tab3:
    render_model_serving_tab()