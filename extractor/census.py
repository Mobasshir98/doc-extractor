"""Member census from a spreadsheet. The model only maps the columns from the first rows;
every row is then read here in code, so 5,000 rows cost the same as 15 and no row can be
made up or dropped by the model."""

from collections import defaultdict
from datetime import date

from extractor.files import UserError, cell_text, column_letter
from extractor.normalize import (
    age_on,
    clean_text,
    format_amount,
    is_blank,
    normalize_gender,
    normalize_relationship,
    parse_amount,
    parse_date,
)

FIELDS = (
    "employee_id",
    "employee_name",
    "member_name",
    "relationship",
    "date_of_birth",
    "gender",
    "sum_insured",
)


def column_index(letter):
    """A -> 0, Z -> 25, AA -> 26. None for anything that is not a column letter."""
    if not letter:
        return None
    letter = letter.strip().upper()
    if not letter.isalpha() or len(letter) > 3:
        return None
    index = 0
    for char in letter:
        index = index * 26 + ord(char) - 64
    return index - 1


def _pick_sheet(sheets, name):
    for sheet in sheets:
        if sheet.name == name:
            return sheet
    return max(sheets, key=lambda sheet: len(sheet.rows))


def build_census(sheets, mapping, today=None):
    today = today or date.today()
    sheet = _pick_sheet(sheets, mapping.sheet)
    columns = {field: column_index(getattr(mapping.columns, field)) for field in FIELDS}
    if columns["member_name"] is None:
        raise UserError("Could not find a column with member names in this spreadsheet.")

    header_row = max(1, min(mapping.header_row, len(sheet.rows)))
    headers = sheet.rows[header_row - 1]
    column_info = {
        field: {
            "letter": column_letter(index),
            "header": cell_text(headers[index]) if index < len(headers) else "",
        }
        for field, index in columns.items()
        if index is not None
    }

    members, skipped = [], []
    for row_number, row in enumerate(sheet.rows[header_row:], start=header_row + 1):
        if all(is_blank(value) for value in row):
            continue
        values = {
            field: row[index] if index is not None and index < len(row) else None
            for field, index in columns.items()
        }
        name = clean_text(values["member_name"])
        details = [values[field] for field in ("relationship", "date_of_birth", "gender")]
        if not name or name.replace(".", "").isdigit() or all(is_blank(value) for value in details):
            skipped.append(
                {
                    "row": row_number,
                    "reason": "No member details, looks like a total or a note",
                    "text": " · ".join(cell_text(value) for value in row if not is_blank(value)),
                }
            )
            continue
        members.append(_read_member(row_number, name, values, mapping.date_order, today))

    _family_checks(members)
    return {
        "sheet": sheet.name,
        "header_row": header_row,
        "columns": column_info,
        "members": members,
        "skipped": skipped,
    }


def _read_member(row_number, name, values, date_order, today):
    issues = []
    raw_relationship = clean_text(values["relationship"])
    relationship = normalize_relationship(raw_relationship)
    if raw_relationship and not relationship:
        issues.append(f"Unknown relationship “{raw_relationship}”")
    elif not raw_relationship:
        issues.append("Relationship missing")

    raw_dob = values["date_of_birth"]
    born = parse_date(raw_dob, date_order)
    age = None
    if born is None:
        issues.append("Date of birth missing" if is_blank(raw_dob) else f"Could not read the date “{cell_text(raw_dob)}”")
    elif born > today:
        issues.append(f"Date of birth {born.strftime('%d %b %Y')} is in the future")
    else:
        age = age_on(born, today)
        if age > 100:
            issues.append(f"Age {age} looks wrong")

    raw_gender = clean_text(values["gender"])
    gender = normalize_gender(raw_gender)
    if raw_gender and not gender:
        issues.append(f"Unknown gender “{raw_gender}”")
    elif not raw_gender:
        issues.append("Gender missing")

    raw_sum = values["sum_insured"]
    sum_insured = parse_amount(raw_sum)
    if not is_blank(raw_sum) and sum_insured is None:
        issues.append(f"Could not read the sum insured “{cell_text(raw_sum)}”")

    employee_id = clean_text(values["employee_id"])
    if not employee_id:
        issues.append("Employee code missing")

    return {
        "row": row_number,
        "employee_id": employee_id,
        "employee_name": clean_text(values["employee_name"]),
        "member_name": name,
        "relationship": relationship,
        "date_of_birth": born.isoformat() if born else None,
        "age": age,
        "gender": gender,
        "sum_insured": sum_insured,
        "raw": {
            "relationship": raw_relationship,
            "date_of_birth": cell_text(raw_dob) or None,
            "gender": raw_gender,
            "sum_insured": cell_text(raw_sum) or None,
        },
        "issues": issues,
        "notes": [],
    }


def _family_checks(members):
    families = defaultdict(list)
    for member in members:
        if member["employee_id"]:
            families[member["employee_id"]].append(member)

    for employee_id, family in families.items():
        selves = [m for m in family if m["relationship"] == "Self"]
        if not selves:
            for member in family:
                member["issues"].append(f"No Self row for employee {employee_id}")
        elif len(selves) > 1:
            for member in selves[1:]:
                member["issues"].append(f"Employee {employee_id} has more than one Self row")
        if selves:
            for member in family:
                if not member["employee_name"]:
                    member["employee_name"] = selves[0]["member_name"]
                    member["notes"].append("Employee name taken from the Self row")

        amounts = {m["sum_insured"] for m in family if m["sum_insured"] is not None}
        if len(amounts) > 1:
            listed = ", ".join(format_amount(amount) for amount in sorted(amounts))
            for member in family:
                member["issues"].append(f"Family has different sums insured ({listed})")

    seen = {}
    for member in members:
        key = (member["employee_id"], member["member_name"].lower(), member["date_of_birth"])
        if key in seen:
            member["issues"].append(f"Duplicate of row {seen[key]}")
        else:
            seen[key] = member["row"]


def census_checks(census):
    members = census["members"]
    checks = []
    employees = {m["employee_id"] for m in members if m["employee_id"]}
    dependents = sum(1 for m in members if m["relationship"] != "Self")
    flagged = [m for m in members if m["issues"]]
    first = members[0]["row"] if members else census["header_row"]
    last = members[-1]["row"] if members else census["header_row"]
    checks.append(
        {
            "level": "ok",
            "field": "members",
            "message": f"{len(members)} members read from sheet “{census['sheet']}”, rows {first} to {last}: "
            f"{len(employees)} employees and {dependents} dependents",
        }
    )
    for member in flagged:
        for issue in member["issues"]:
            checks.append(
                {
                    "level": "warning",
                    "field": f"row.{member['row']}",
                    "message": f"Row {member['row']} ({member['member_name']}): {issue}",
                }
            )
    if not flagged:
        checks.append({"level": "ok", "field": "members", "message": "Every row passed the checks"})
    for row in census["skipped"]:
        checks.append(
            {
                "level": "info",
                "field": f"row.{row['row']}",
                "message": f"Row {row['row']} skipped: {row['reason']} ({row['text']})",
            }
        )
    return checks
