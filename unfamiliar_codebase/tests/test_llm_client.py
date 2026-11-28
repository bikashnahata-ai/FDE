"""Tests for the LLM client error handling."""

import json
import pytest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError, URLError

from src.llm_client import call_llm, _extract_openai_text


@pytest.fixture
def set_openai_provider():
    """Fixture to set OpenAI as the configured provider."""
    with patch("src.llm_client.config.LLM_PROVIDER", "openai"), \
         patch("src.llm_client.config.OPENAI_API_KEY", "test-key"):
        yield


@pytest.fixture
def set_anthropic_provider():
    """Fixture to set Anthropic as the configured provider."""
    with patch("src.llm_client.config.LLM_PROVIDER", "anthropic"), \
         patch("src.llm_client.config.ANTHROPIC_API_KEY", "test-key"):
        yield


def test_call_llm_anthropic_empty_response_returns_error(set_anthropic_provider):
    """Empty Anthropic responses should return an error, not a silent empty string."""
    with patch("src.llm_client._post", return_value={"content": []}):
        result = call_llm("test prompt")
    assert result.startswith("Error calling"), f"Expected error message, got: {result}"
    assert "Provider response did not contain generated text" in result


def test_call_llm_anthropic_malformed_content_returns_error(set_anthropic_provider):
    """Malformed Anthropic content (not containing text) should return an error."""
    with patch("src.llm_client._post", return_value={"content": [{"type": "text"}]}):
        result = call_llm("test prompt")
    assert result.startswith("Error calling"), f"Expected error message, got: {result}"
    assert "Provider response did not contain generated text" in result


def test_call_llm_anthropic_valid_response_returns_text(set_anthropic_provider):
    """Valid Anthropic responses should return extracted text."""
    with patch("src.llm_client._post", return_value={"content": [{"text": "Generated answer"}]}):
        result = call_llm("test prompt")
    assert result == "Generated answer"
    assert not result.startswith("Error")


def test_call_llm_openai_empty_response_returns_error(set_openai_provider):
    """Empty OpenAI responses should return an error, not a silent empty string."""
    with patch("src.llm_client._post", return_value={"choices": [{"message": {"content": ""}}]}):
        result = call_llm("test prompt")
    assert result.startswith("Error calling"), f"Expected error message, got: {result}"
    assert "Provider response did not contain generated text" in result


def test_call_llm_openai_valid_response_returns_text(set_openai_provider):
    """Valid OpenAI responses should return extracted text."""
    with patch("src.llm_client._post", return_value={"choices": [{"message": {"content": "Generated answer"}}]}):
        result = call_llm("test prompt")
    assert result == "Generated answer"
    assert not result.startswith("Error")


def test_call_llm_handles_network_errors(set_openai_provider):
    """Network errors should return readable error messages."""
    with patch("src.llm_client._post", side_effect=URLError("Connection refused")):
        result = call_llm("test prompt")
    assert result.startswith("Error calling"), f"Expected error message, got: {result}"
    assert "Connection refused" in result


def test_call_llm_handles_json_errors(set_openai_provider):
    """JSON decode errors should return readable error messages."""
    with patch("src.llm_client._post", side_effect=json.JSONDecodeError("Invalid JSON", "", 0)):
        result = call_llm("test prompt")
    assert result.startswith("Error calling"), f"Expected error message, got: {result}"


def test_extract_openai_text_raises_on_missing_content():
    """OpenAI text extraction should raise ValueError when content is missing."""
    with pytest.raises(ValueError, match="Provider response did not contain generated text"):
        _extract_openai_text({"choices": []})


def test_extract_openai_text_raises_on_malformed_response():
    """OpenAI text extraction should raise ValueError for malformed responses."""
    with pytest.raises(ValueError, match="Provider response did not contain generated text"):
        _extract_openai_text({"choices": [{"message": {"content": None}}]})


def test_call_llm_handles_json_errors():
    """JSON decode errors should return readable error messages."""
    with patch("src.llm_client._post", side_effect=json.JSONDecodeError("Invalid JSON", "", 0)):
        result = call_llm("test prompt")
    assert result.startswith("Error:"), f"Expected error message, got: {result}"


def test_extract_openai_text_raises_on_missing_content():
    """OpenAI text extraction should raise ValueError when content is missing."""
    with pytest.raises(ValueError, match="Provider response did not contain generated text"):
        _extract_openai_text({"choices": []})


def test_extract_openai_text_raises_on_malformed_response():
    """OpenAI text extraction should raise ValueError for malformed responses."""
    with pytest.raises(ValueError, match="Provider response did not contain generated text"):
        _extract_openai_text({"choices": [{"message": {"content": None}}]})
