"""Parse and validate inclusive date range filters."""

import re
from datetime import date


dateRangePattern = re.compile(r"(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})")


def parseDateRangeFilter(filterValue: str) -> tuple[date, date]:
	"""Parse a ``YYYY-MM-DD..YYYY-MM-DD`` filter into inclusive date bounds."""
	if not isinstance(filterValue, str):
		raise ValueError("Date range filter must be a string")

	match = dateRangePattern.fullmatch(filterValue)
	if match is None:
		raise ValueError("Date range filter must use YYYY-MM-DD..YYYY-MM-DD format")

	startValue, endValue = match.groups()
	try:
		startDate = date.fromisoformat(startValue)
		endDate = date.fromisoformat(endValue)
	except ValueError as error:
		raise ValueError("Date range filter contains an invalid calendar date") from error

	if startDate > endDate:
		raise ValueError("Date range start must be on or before the end")

	return startDate, endDate