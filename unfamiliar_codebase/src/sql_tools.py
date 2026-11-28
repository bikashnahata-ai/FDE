"""Safe SQL execution helpers."""

from .config import get_db_connection
from .safety import validate_sql


def execute_sql_query(query: str) -> list[dict]:
	"""Validate and execute a read-only SQL query against MySQL."""
	connection = None
	cursor = None
	try:
		validated_query = validate_sql(query)
		connection = get_db_connection()
		cursor = connection.cursor(dictionary=True)
		cursor.execute(validated_query)
		return cursor.fetchall()
	except Exception as error:
		return {"error": str(error)}
	finally:
		if cursor is not None:
			cursor.close()
		if connection is not None:
			connection.close()