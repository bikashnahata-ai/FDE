from unittest.mock import Mock, patch

import pytest
import requests

from src.user_profile import fetch_user_profile


def test_fetch_user_profile_sends_bearer_token_and_returns_json_object():
	response = Mock()
	response.json.return_value = {"id": "user-123", "name": "Avery"}
	with patch("src.user_profile.requests.get", return_value=response) as get:
		profile = fetch_user_profile("https://example.test/me", "token-123", timeout=3.0)

	assert profile == {"id": "user-123", "name": "Avery"}
	get.assert_called_once_with(
		"https://example.test/me",
		headers={"Accept": "application/json", "Authorization": "Bearer token-123"},
		timeout=3.0,
	)
	response.raise_for_status.assert_called_once_with()


def test_fetch_user_profile_works_without_access_token():
	response = Mock()
	response.json.return_value = {"id": "user-123"}
	with patch("src.user_profile.requests.get", return_value=response) as get:
		assert fetch_user_profile("https://example.test/me") == {"id": "user-123"}

	assert get.call_args.kwargs["headers"] == {"Accept": "application/json"}


def test_fetch_user_profile_rejects_non_object_json():
	response = Mock()
	response.json.return_value = [{"id": "user-123"}]
	with patch("src.user_profile.requests.get", return_value=response):
		with pytest.raises(ValueError, match="JSON object"):
			fetch_user_profile("https://example.test/me")


def test_fetch_user_profile_propagates_http_errors():
	response = Mock()
	response.raise_for_status.side_effect = requests.HTTPError("unauthorized")
	with patch("src.user_profile.requests.get", return_value=response):
		with pytest.raises(requests.HTTPError, match="unauthorized"):
			fetch_user_profile("https://example.test/me")