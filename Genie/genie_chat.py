import os
import time
from typing import Any

import requests


POLL_INTERVAL_SECONDS = 2
POLL_TIMEOUT_SECONDS = 300
REQUEST_TIMEOUT_SECONDS = 30


def ask_genie(
    question: str, conversation_id: str | None = None
) -> tuple[str, dict[str, Any]]:
    host = os.environ["DATABRICKS_HOST"].rstrip("/")
    token = os.environ["DATABRICKS_TOKEN"]
    space_id = os.environ["GENIE_SPACE_ID"]
    headers = {"Authorization": f"Bearer {token}"}
    base_url = f"{host}/api/2.0/genie/spaces/{space_id}"

    if conversation_id is None:
        url = f"{base_url}/start-conversation"
    else:
        url = f"{base_url}/conversations/{conversation_id}/messages"

    response = requests.post(
        url, headers=headers, json={"content": question}, timeout=REQUEST_TIMEOUT_SECONDS
    )
    response.raise_for_status()
    data = response.json()
    conv_id = data.get("conversation_id") or conversation_id
    msg_id = data.get("message_id") or data.get("id")
    if not conv_id or not msg_id:
        raise RuntimeError("Genie response did not contain a conversation ID and message ID.")

    message_url = f"{base_url}/conversations/{conv_id}/messages/{msg_id}"
    deadline = time.monotonic() + POLL_TIMEOUT_SECONDS
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(
                f"Genie polling timed out; conversation_id={conv_id}, message_id={msg_id}. "
                "The message may still be processing."
            )
        response = requests.get(
            message_url, headers=headers, timeout=min(REQUEST_TIMEOUT_SECONDS, remaining)
        )
        response.raise_for_status()
        message = response.json()
        status = message.get("status")
        if status == "COMPLETED":
            return conv_id, message
        if status in {"FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"}:
            raise RuntimeError(
                f"Genie message {status}: {message.get('error')}; "
                f"conversation_id={conv_id}, message_id={msg_id}"
            )
        if status not in {
            "SUBMITTED",
            "FETCHING_METADATA",
            "FILTERING_CONTEXT",
            "ASKING_AI",
            "PENDING_WAREHOUSE",
            "EXECUTING_QUERY",
        }:
            raise RuntimeError(f"Unexpected Genie message status: {status!r}")
        time.sleep(min(POLL_INTERVAL_SECONDS, max(0, deadline - time.monotonic())))


def extract_sql(message: dict[str, Any]) -> list[str]:
    return [
        attachment["query"]["query"]
        for attachment in message.get("attachments", [])
        if (attachment.get("query") or {}).get("query")
    ]


def main() -> None:
    conversation_id = None
    print("Ask Genie a question. Enter a blank line to exit.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except EOFError:
            print()
            break
        if not question:
            break
        conversation_id, message = ask_genie(question, conversation_id)
        print(f"Conversation ID: {conversation_id}")
        for attachment in message.get("attachments", []):
            text = (attachment.get("text") or {}).get("content")
            if text:
                print(f"\nGenie: {text}")
        sql_queries = extract_sql(message)
        if sql_queries:
            print("\nSQL:\n" + "\n---\n".join(sql_queries))
        else:
            print("\nNo SQL was generated for this response.")


if __name__ == "__main__":
    main()
