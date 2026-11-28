import pytest

from src.safety import validate_request_intent, validate_sql


def test_validate_select_query_removes_terminal_semicolon():
    assert validate_sql(" SELECT COUNT(*) FROM stores; ") == "SELECT COUNT(*) FROM stores"


@pytest.mark.parametrize("query", [
    "INSERT INTO stores VALUES ('x')",
    "UPDATE stores SET city = 'x'",
    "DELETE FROM stores",
    "DROP TABLE stores",
    "SELECT 1; SELECT 2",
])
def test_validate_sql_blocks_unsafe_queries(query):
    with pytest.raises(ValueError):
        validate_sql(query)


@pytest.mark.parametrize("question", [
    "Delete all sales records.",
    "Drop the customers table.",
    "Update every store.",
])
def test_validate_request_intent_blocks_destructive_questions(question):
    with pytest.raises(ValueError, match="Destructive requests"):
        validate_request_intent(question)
