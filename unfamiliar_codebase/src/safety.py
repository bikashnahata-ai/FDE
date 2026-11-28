import re

BLOCKED = ["insert", "update", "delete", "drop", "alter", "truncate", "create", "replace"]


def validate_request_intent(question: str) -> None:
    """Reject destructive natural-language requests before SQL generation."""
    if any(re.search(rf"\b{word}\b", question, flags=re.IGNORECASE) for word in BLOCKED):
        raise ValueError("Destructive requests are not supported. Only read-only questions are allowed.")

def validate_sql(sql: str) -> str:
    cleaned = sql.strip().lower()
    if not cleaned.startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in cleaned.rstrip(";"):
        raise ValueError("Multiple SQL statements are not allowed.")
    if any(re.search(rf"\b{word}\b", cleaned) for word in BLOCKED):
        raise ValueError("Destructive or write SQL is blocked.")
    return sql.strip().rstrip(";")
