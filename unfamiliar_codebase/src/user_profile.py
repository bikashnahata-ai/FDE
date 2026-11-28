"""Helpers for retrieving user profile data from an API."""

from typing import Any

import requests


def fetchUserProfile(
	url: str,
	accessToken: str | None = None,
	timeout: float = 10.0,
) -> dict[str, Any]:
	"""Fetch a user profile JSON object from the given API endpoint."""
	headers = {"Accept": "application/json"}
	if accessToken:
		headers["Authorization"] = f"Bearer {accessToken}"

	response = requests.get(url, headers=headers, timeout=timeout)
	response.raise_for_status()
	profile = response.json()
	if not isinstance(profile, dict):
		raise ValueError("User profile API response must be a JSON object")
	return profile


fetch_user_profile = fetchUserProfile