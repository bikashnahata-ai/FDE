import os
import unittest
from unittest.mock import Mock, patch

import genie_chat


class GenieChatTests(unittest.TestCase):
    def setUp(self) -> None:
        self.environment = patch.dict(
            os.environ,
            {
                "DATABRICKS_HOST": "https://workspace.example/",
                "DATABRICKS_TOKEN": "test-token",
                "GENIE_SPACE_ID": "space",
            },
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

    @patch("genie_chat.time.sleep")
    @patch("genie_chat.requests.get")
    @patch("genie_chat.requests.post")
    def test_start_then_follow_up(self, post: Mock, get: Mock, sleep: Mock) -> None:
        post.side_effect = [
            Mock(json=Mock(return_value={"conversation_id": "conv", "message_id": "first"})),
            Mock(json=Mock(return_value={"conversation_id": "conv", "message_id": "second"})),
        ]
        get.side_effect = [
            Mock(json=Mock(return_value={"status": "SUBMITTED"})),
            Mock(json=Mock(return_value={"status": "COMPLETED", "attachments": [
                {"query": {"query": "SELECT 1"}},
                {"text": {"content": "Answer"}},
            ]})),
            Mock(json=Mock(return_value={"status": "COMPLETED", "attachments": []})),
        ]

        conversation_id, first = genie_chat.ask_genie("first question")
        _, second = genie_chat.ask_genie("follow-up", conversation_id)

        self.assertEqual(conversation_id, "conv")
        self.assertEqual(genie_chat.extract_sql(first), ["SELECT 1"])
        self.assertEqual(genie_chat.extract_sql(second), [])
        self.assertEqual(
            post.call_args_list[1].args[0],
            "https://workspace.example/api/2.0/genie/spaces/space/conversations/conv/messages",
        )
        self.assertEqual(
            get.call_args_list[0].args[0],
            "https://workspace.example/api/2.0/genie/spaces/space/conversations/conv/messages/first",
        )
        sleep.assert_called_once()

    @patch("genie_chat.requests.get")
    @patch("genie_chat.requests.post")
    def test_failed_message_reports_error(self, post: Mock, get: Mock) -> None:
        post.return_value.json.return_value = {"conversation_id": "conv", "message_id": "msg"}
        get.return_value.json.return_value = {
            "status": "FAILED",
            "error": {"error": "warehouse unavailable"},
        }
        with self.assertRaisesRegex(RuntimeError, "warehouse unavailable"):
            genie_chat.ask_genie("question")

    @patch("genie_chat.time.monotonic", side_effect=[0, 301])
    @patch("genie_chat.requests.get")
    @patch("genie_chat.requests.post")
    def test_timeout_reports_ids(self, post: Mock, get: Mock, clock: Mock) -> None:
        post.return_value.json.return_value = {"conversation_id": "conv", "message_id": "msg"}
        with self.assertRaisesRegex(TimeoutError, "conversation_id=conv, message_id=msg"):
            genie_chat.ask_genie("question")
        get.assert_not_called()

    @patch("genie_chat.requests.post")
    def test_missing_ids_are_rejected(self, post: Mock) -> None:
        post.return_value.json.return_value = {"message_id": "msg"}
        with self.assertRaisesRegex(RuntimeError, "conversation ID and message ID"):
            genie_chat.ask_genie("question")


if __name__ == "__main__":
    unittest.main()
