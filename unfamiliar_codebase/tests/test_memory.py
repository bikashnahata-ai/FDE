from src.memory import ConversationMemory
from src.graph import _describe_sql_sources, _preserve_previous_filters, _is_provenance_question, generate_sql
from unittest.mock import patch


def test_memory_keeps_recent_turns_and_formats_context():
    memory = ConversationMemory(max_turns=2)
    memory.add_turn("first", "SELECT 1", "one")
    memory.add_turn("second", "SELECT 2", "two")
    memory.add_turn("third", "SELECT 3", "three")
    context = memory.context()
    assert "first" not in context
    assert "second" in context
    assert "third" in context


def test_memory_clear_removes_context():
    memory = ConversationMemory()
    memory.add_turn("question", "SELECT 1", "answer")
    memory.clear()
    assert memory.context() == "No previous conversation."


def test_memory_reloads_turns_from_storage(tmp_path):
    storage_path = tmp_path / "conversation.json"
    first_memory = ConversationMemory(storage_path=storage_path)
    first_memory.add_turn("question", "SELECT 1", "answer")

    second_memory = ConversationMemory(storage_path=storage_path)

    assert "question" in second_memory.context()
    assert "SELECT 1" in second_memory.context()


def test_memory_clear_persists_across_instances(tmp_path):
    storage_path = tmp_path / "conversation.json"
    memory = ConversationMemory(storage_path=storage_path)
    memory.add_turn("question", "SELECT 1", "answer")
    memory.clear()

    assert ConversationMemory(storage_path=storage_path).context() == "No previous conversation."


def test_follow_up_sql_prompt_requires_preserving_previous_filters():
    state = {
        "question": "Now show only the Online sales channel.",
        "memory_context": (
            "Q: What are the total units sold for the Groceries category?\n"
            "SQL: SELECT SUM(st.units_sold) FROM sales_transactions st "
            "JOIN products p ON st.product_id = p.product_id "
            "WHERE p.category = 'Groceries'\n"
            "A: Total units sold: 100"
        ),
        "attempts": 0,
    }
    with patch("src.graph.call_llm", return_value="SELECT 1") as call_llm:
        generate_sql(state)

    prompt = call_llm.call_args.args[0]
    assert "preserve every" in prompt
    assert "p.category = 'Groceries'" in prompt
    assert "sales_channel = 'Online'" in prompt


def test_follow_up_sql_preserves_previous_filter_in_generated_query():
    memory_context = (
        "Q: How many total returns were recorded due to 'Late Delivery'?\n"
        "SQL: SELECT COUNT(*) FROM returns WHERE returns.return_reason = 'Late Delivery'\n"
        "A: 11 returns."
    )
    new_sql = (
        "SELECT * FROM returns "
        "JOIN sales_transactions ON returns.order_id = sales_transactions.order_id "
        "JOIN stores ON sales_transactions.store_id = stores.store_id "
        "WHERE stores.region = 'North'"
    )

    result = _preserve_previous_filters(new_sql, memory_context)

    assert "returns.return_reason = 'Late Delivery'" in result
    assert "stores.region = 'North'" in result


def test_destructive_question_is_blocked_before_llm_call():
    with patch("src.graph.call_llm") as call_llm:
        result = generate_sql({"question": "Delete all sales records.", "attempts": 0})

    assert result["error"] == "Destructive requests are not supported. Only read-only questions are allowed."
    call_llm.assert_not_called()


def test_provenance_question_identifies_tables_and_fields():
    sql = (
        "SELECT p.category, SUM(st.units_sold * st.unit_price) AS revenue, "
        "COUNT(r.return_id) AS returns "
        "FROM products p "
        "JOIN sales_transactions st ON st.product_id = p.product_id "
        "LEFT JOIN returns r ON r.order_id = st.order_id "
        "GROUP BY p.category"
    )

    assert _is_provenance_question("What data did you use for this answer?")
    answer = _describe_sql_sources(sql)
    assert "Tables: products, sales_transactions, returns" in answer
    assert "products.category" in answer
    assert "sales_transactions.units_sold" in answer
    assert "returns.return_id" in answer
