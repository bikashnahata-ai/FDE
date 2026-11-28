"""Provider-agnostic LLM client used by the SQL agent."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import config


def _post(url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
	request = Request(
		url,
		data=json.dumps(payload).encode("utf-8"),
		headers={"Content-Type": "application/json", **headers},
		method="POST",
	)
	with urlopen(request, timeout=float(os.getenv("LLM_REQUEST_TIMEOUT", "60"))) as response:
		result = json.loads(response.read().decode("utf-8"))
	if not isinstance(result, dict):
		raise ValueError("Provider returned an invalid JSON response")
	return result


def _messages(prompt: str, system_prompt: str) -> list[dict[str, str]]:
	messages = []
	if system_prompt.strip():
		messages.append({"role": "system", "content": system_prompt})
	messages.append({"role": "user", "content": prompt})
	return messages


def _extract_openai_text(response: dict[str, Any]) -> str:
	choices = response.get("choices", [])
	if choices and isinstance(choices[0], dict):
		message = choices[0].get("message", {})
		if isinstance(message, dict) and isinstance(message.get("content"), str):
			return message["content"].strip()
	raise ValueError("Provider response did not contain generated text")


def call_llm(prompt: str, system_prompt: str = "") -> str:
	"""Return generated text, or a readable error string on request failure."""
	provider = config.LLM_PROVIDER.strip().lower()
	if not provider:
		if config.TIGER_AI_GATEWAY_URL and config.TIGER_AI_GATEWAY_API_KEY:
			provider = "tiger"
		elif config.ANTHROPIC_API_KEY:
			provider = "anthropic"
		elif config.OPENAI_API_KEY:
			provider = "openai"
	if provider in {"tiger", "gateway", "tiger_ai_gateway"}:
		if not config.TIGER_AI_GATEWAY_URL or not config.TIGER_AI_GATEWAY_API_KEY or not config.TIGER_AI_GATEWAY_MODEL:
			return "Error: Tiger AI Gateway configuration is incomplete"
		payload = {"model": config.TIGER_AI_GATEWAY_MODEL, "max_tokens": 5120, "messages": _messages(prompt, system_prompt)}
		url = config.TIGER_AI_GATEWAY_URL
		headers = {"Authorization": f"Bearer {config.TIGER_AI_GATEWAY_API_KEY}"}
	elif provider == "anthropic":
		if not config.ANTHROPIC_API_KEY:
			return "Error: Anthropic API key is not configured"
		payload = {"model": config.ANTHROPIC_MODEL, "max_tokens": 5120, "messages": [{"role": "user", "content": prompt}]}
		if system_prompt.strip():
			payload["system"] = system_prompt
		url = os.getenv("ANTHROPIC_API_URL", "https://api.anthropic.com/v1/messages")
		headers = {"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"}
	else:
		if provider != "openai" or not config.OPENAI_API_KEY:
			return "Error: no configured LLM provider"
		payload = {"model": config.OPENAI_MODEL, "max_tokens": 5120, "messages": _messages(prompt, system_prompt)}
		url = os.getenv("OPENAI_API_URL", "https://api.openai.com/v1/chat/completions")
		headers = {"Authorization": f"Bearer {config.OPENAI_API_KEY}"}
	try:
		response = _post(url, headers, payload)
		if provider == "anthropic":
			content = response.get("content", [])
			text = "".join(item.get("text", "") for item in content if isinstance(item, dict)).strip()
			if not text:
				raise ValueError("Provider response did not contain generated text")
			return text
		result = _extract_openai_text(response)
		if not result:
			raise ValueError("Provider response did not contain generated text")
		return result
	except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as error:
		return f"Error calling {provider}: {getattr(error, 'reason', str(error))}"