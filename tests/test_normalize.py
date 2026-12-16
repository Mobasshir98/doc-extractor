from datetime import date, datetime

import pytest

from extractor.normalize import (
    format_amount,
    normalize_gender,
    normalize_relationship,
    parse_amount,
    parse_date,
)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("21/07/1987", date(1987, 7, 21)),
        ("05-08-2012", date(2012, 8, 5)),
        ("11.05.1987", date(1987, 5, 11)),
        ("1991-11-02", date(1991, 11, 2)),
        ("14-Feb-1993", date(1993, 2, 14)),
        ("14 february 93", date(1993, 2, 14)),
        ("Feb 14, 1993", date(1993, 2, 14)),
        ("1987-07-21 00:00:00", date(1987, 7, 21)),
        ("19870721", date(1987, 7, 21)),
        (datetime(1984, 3, 12), date(1984, 3, 12)),
        (31852, date(1987, 3, 16)),
    ],
)
def test_dates_in_common_formats_are_read_day_first(value, expected):
    assert parse_date(value) == expected


def test_a_month_first_column_is_read_month_first():
    assert parse_date("07/21/1987", "MDY") == date(1987, 7, 21)
    assert parse_date("03/04/1990", "MDY") == date(1990, 3, 4)


def test_a_day_over_12_in_a_month_first_column_still_reads():
    assert parse_date("21/07/1987", "MDY") == date(1987, 7, 21)


def test_text_that_is_not_a_date_gives_none():
    assert parse_date("to be shared") is None
    assert parse_date("31/02/1990") is None
    assert parse_date("") is None


@pytest.mark.parametrize(
    "value, expected",
    [
        (300000, 300000),
        ("3,00,000", 300000),
        ("Rs. 3,00,000", 300000),
        ("₹ 5,00,000", 500000),
        ("3L", 300000),
        ("5 Lakhs", 500000),
        ("1.5 cr", 15000000),
        ("50k", 50000),
    ],
)
def test_amounts_are_read_with_indian_units(value, expected):
    assert parse_amount(value) == expected


def test_an_amount_with_words_gives_none():
    assert parse_amount("as per policy") is None


@pytest.mark.parametrize(
    "value, expected",
    [
        ("SELF", "Self"),
        ("Employee", "Self"),
        ("Wife", "Spouse"),
        ("husband", "Spouse"),
        ("daughter", "Daughter"),
        ("Father-in-law", "Father-in-law"),
        ("Spose", None),
        ("", None),
    ],
)
def test_relationships_map_to_one_name(value, expected):
    assert normalize_relationship(value) == expected


def test_genders_map_from_letters_and_words():
    assert [normalize_gender(v) for v in ("M", "f", "Male", "female", "x")] == ["Male", "Female", "Male", "Female", None]


def test_amounts_are_formatted_with_indian_grouping():
    assert format_amount(158700) == "1,58,700"
    assert format_amount(17800.5) == "17,800.50"
    assert format_amount(950) == "950"
    assert format_amount(10000000) == "1,00,00,000"
