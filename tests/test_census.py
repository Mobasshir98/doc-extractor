from datetime import date

import pytest

from extractor.census import build_census, census_checks, column_index
from extractor.files import Sheet, UserError, read_sheets
from extractor.schemas import CensusColumns, CensusMapping

TODAY = date(2026, 12, 16)

MAPPING = CensusMapping(
    sheet="Census",
    header_row=4,
    columns=CensusColumns(
        employee_id="B",
        employee_name="C",
        member_name="D",
        relationship="E",
        date_of_birth="F",
        gender="G",
        sum_insured="H",
    ),
    date_order="DMY",
)


@pytest.fixture
def census(sample):
    return build_census(read_sheets(sample("member-census.xlsx"), "xlsx"), MAPPING, TODAY)


def _by_row(census):
    return {member["row"]: member for member in census["members"]}


def test_every_member_row_is_read_and_the_total_row_is_skipped(census):
    assert len(census["members"]) == 27
    assert [row["row"] for row in census["skipped"]] == [34]
    assert census["columns"]["date_of_birth"] == {"letter": "F", "header": "D.O.B"}


def test_messy_values_come_out_in_one_format(census):
    rows = _by_row(census)
    assert rows[5]["relationship"] == "Self" and rows[5]["date_of_birth"] == "1984-03-12"
    assert rows[6]["relationship"] == "Spouse" and rows[6]["raw"]["relationship"] == "Wife"
    assert rows[7]["date_of_birth"] == "2012-08-05"
    assert rows[8]["relationship"] == "Self" and rows[8]["gender"] == "Female"
    assert rows[10]["sum_insured"] == 300000
    assert rows[16]["sum_insured"] == 500000
    assert rows[22]["date_of_birth"] == "1987-05-11"
    assert rows[24]["relationship"] == "Father-in-law"


def test_the_problem_rows_are_flagged_and_the_clean_ones_are_not(census):
    flagged = {member["row"]: member["issues"] for member in census["members"] if member["issues"]}
    assert flagged == {
        12: ["Date of birth missing"],
        14: ["Unknown relationship “Spose”"],
        20: ["Duplicate of row 19"],
        26: ["Date of birth 15 Mar 2031 is in the future"],
    }


def test_a_blank_employee_name_is_taken_from_the_self_row(census):
    manoj = _by_row(census)[32]
    assert manoj["employee_name"] == "Manoj Verma"
    assert manoj["notes"] == ["Employee name taken from the Self row"]


def test_ages_are_worked_out_from_the_date_of_birth(census):
    assert _by_row(census)[5]["age"] == 42


def test_checks_list_the_summary_issues_and_skipped_rows(census):
    checks = census_checks(census)
    assert checks[0]["message"].startswith("27 members read from sheet “Census”, rows 5 to 32: 11 employees and 16 dependents")
    assert sum(1 for check in checks if check["level"] == "warning") == 4
    assert checks[-1]["level"] == "info"


def test_a_family_with_two_sums_insured_or_no_self_row_is_flagged():
    sheet = Sheet(
        "S",
        [
            ["Code", "Name", "Relation", "DOB", "Gender", "SI"],
            ["E1", "Asha", "Self", "01/01/1990", "F", "3L"],
            ["E1", "Ravi", "Husband", "01/01/1989", "M", "5L"],
            ["E2", "Mina", "Mother", "01/01/1960", "F", "3L"],
        ],
    )
    mapping = CensusMapping(
        sheet="S",
        header_row=1,
        columns=CensusColumns(
            employee_id="A", employee_name=None, member_name="B", relationship="C",
            date_of_birth="D", gender="E", sum_insured="F",
        ),
        date_order="DMY",
    )
    issues = {m["member_name"]: m["issues"] for m in build_census([sheet], mapping, TODAY)["members"]}
    assert issues["Asha"] == ["Family has different sums insured (3,00,000, 5,00,000)"]
    assert issues["Mina"] == ["No Self row for employee E2"]


def test_a_mapping_without_a_member_name_column_is_refused(sample):
    mapping = MAPPING.model_copy(update={"columns": MAPPING.columns.model_copy(update={"member_name": None})})
    with pytest.raises(UserError):
        build_census(read_sheets(sample("member-census.xlsx"), "xlsx"), mapping, TODAY)


def test_column_letters_turn_into_indexes():
    assert [column_index(letter) for letter in ("A", "h", "AA", "", "7")] == [0, 7, 26, None, None]
