"""Conversation memory for follow-up questions."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ConversationMemory:
	"""Keep recent turns in memory and optionally persist them between runs."""
	max_turns: int = 5
	storage_path: str | Path | None = None
	turns: list[dict[str, str]] = field(default_factory=list)

	def __post_init__(self) -> None:
		if self.storage_path is None:
			return
		path = Path(self.storage_path)
		if not path.exists():
			return
		try:
			stored_turns = json.loads(path.read_text(encoding="utf-8"))
		except (OSError, json.JSONDecodeError):
			return
		if isinstance(stored_turns, list) and all(isinstance(turn, dict) for turn in stored_turns):
			self.turns = stored_turns[-self.max_turns :]

	def add_turn(self, question: str, sql: str, answer: str) -> None:
		self.turns.append({"question": question, "sql": sql, "answer": answer})
		self.turns = self.turns[-self.max_turns :]
		self._save()

	def context(self) -> str:
		if not self.turns:
			return "No previous conversation."
		return "\n".join(
			f"Q: {turn['question']}\nSQL: {turn['sql']}\nA: {turn['answer']}"
			for turn in self.turns
		)

	def clear(self) -> None:
		self.turns.clear()
		self._save()

	def _save(self) -> None:
		if self.storage_path is None:
			return
		path = Path(self.storage_path)
		try:
			path.write_text(json.dumps(self.turns, indent=2), encoding="utf-8")
		except OSError:
			return