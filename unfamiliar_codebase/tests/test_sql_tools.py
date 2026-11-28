from unittest.mock import Mock, patch

from src.sql_tools import execute_sql_query


def test_execute_sql_query_returns_dictionary_rows():
    connection = Mock()
    connection.cursor.return_value.fetchall.return_value = [{"store_count": 15}]
    with patch("src.sql_tools.get_db_connection", return_value=connection):
        assert execute_sql_query("SELECT COUNT(*) AS store_count FROM stores") == [{"store_count": 15}]
    connection.cursor.assert_called_once_with(dictionary=True)
    connection.cursor.return_value.execute.assert_called_once_with("SELECT COUNT(*) AS store_count FROM stores")
    connection.close.assert_called_once_with()


def test_execute_sql_query_returns_validation_error_without_connecting():
    with patch("src.sql_tools.get_db_connection") as get_connection:
        result = execute_sql_query("DROP TABLE stores")
    assert result == {"error": "Only SELECT queries are allowed."}
    get_connection.assert_not_called()


def test_execute_sql_query_returns_database_error():
    with patch("src.sql_tools.get_db_connection", side_effect=RuntimeError("database unavailable")):
        assert execute_sql_query("SELECT 1") == {"error": "database unavailable"}
