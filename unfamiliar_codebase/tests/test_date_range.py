from datetime import date

import pytest

from src.date_range import parseDateRangeFilter


def test_parse_date_range_filter_returns_inclusive_date_bounds():
	assert parseDateRangeFilter("2024-01-01..2024-01-31") == (
		date(2024, 1, 1),
		date(2024, 1, 31),
	)


def test_parse_date_range_filter_accepts_a_single_day():
	assert parseDateRangeFilter("2024-02-29..2024-02-29") == (
		date(2024, 2, 29),
		date(2024, 2, 29),
	)


@pytest.mark.parametrize(
	"filterValue",
	[
		"2024-1-01..2024-01-31",
		"2024-01-01 to 2024-01-31",
		"2024-01-01..2024-01-31..2024-02-01",
	],
)
def test_parse_date_range_filter_rejects_malformed_format(filterValue):
	with pytest.raises(ValueError, match="YYYY-MM-DD"):
		parseDateRangeFilter(filterValue)


def test_parse_date_range_filter_rejects_invalid_calendar_dates():
	with pytest.raises(ValueError, match="invalid calendar date"):
		parseDateRangeFilter("2024-02-30..2024-03-01")


def test_parse_date_range_filter_rejects_reversed_bounds():
	with pytest.raises(ValueError, match="on or before"):
		parseDateRangeFilter("2024-02-01..2024-01-31")


def test_parse_date_range_filter_rejects_non_string_input():
	with pytest.raises(ValueError, match="must be a string"):
		parseDateRangeFilter(None)