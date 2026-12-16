"""The extracted result as an Excel file, one sheet per table."""

import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="257DE0")


def _safe(value):
    # text from an uploaded document must never become a formula when the file is opened
    if isinstance(value, str) and value[:1] in ("=", "+", "@", "\t", "\r"):
        return "'" + value
    return value


def _add_table(workbook, title, headers, rows):
    sheet = workbook.create_sheet(title)
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
    for row in rows:
        sheet.append([_safe(value) for value in row])
    for index, header in enumerate(headers, start=1):
        width = max([len(str(header))] + [len(str(row[index - 1] or "")) for row in rows])
        sheet.column_dimensions[get_column_letter(index)].width = min(max(width + 2, 8), 60)
    sheet.freeze_panes = "A2"
    return sheet


def _fields(data, skip):
    rows = []
    for key, value in data.items():
        if key in skip:
            continue
        if isinstance(value, dict):
            for inner, inner_value in value.items():
                rows.append([f"{key} {inner}".replace("_", " "), inner_value])
        else:
            rows.append([key.replace("_", " "), value])
    return rows


def to_xlsx(result):
    workbook = Workbook()
    workbook.remove(workbook.active)
    data = result.get("data") or {}
    kind = result.get("document_type")

    if kind == "invoice":
        _add_table(workbook, "Invoice", ["Field", "Value"], _fields(data, ("line_items", "taxes")))
        _add_table(
            workbook,
            "Line items",
            ["#", "Description", "HSN/SAC", "Quantity", "Unit price", "Amount"],
            [
                [i, line["description"], line["hsn_sac"], line["quantity"], line["unit_price"], line["amount"]]
                for i, line in enumerate(data.get("line_items") or [], start=1)
            ],
        )
        _add_table(
            workbook,
            "Taxes",
            ["Tax", "Rate %", "Amount"],
            [[tax["name"], tax["rate_percent"], tax["amount"]] for tax in data.get("taxes") or []],
        )
    elif kind == "insurance_policy":
        _add_table(workbook, "Policy", ["Field", "Value"], _fields(data, ("members", "benefits")))
        _add_table(
            workbook,
            "Members",
            ["Name", "Relationship", "Gender", "Date of birth", "Age"],
            [
                [m["name"], m["relationship"], m["gender"], m["date_of_birth"], m["age"]]
                for m in data.get("members") or []
            ],
        )
        _add_table(
            workbook,
            "Benefits",
            ["Benefit", "Limit"],
            [[b["name"], b["limit"]] for b in data.get("benefits") or []],
        )
    elif kind == "census":
        _add_table(
            workbook,
            "Members",
            [
                "Source row",
                "Employee code",
                "Employee name",
                "Member name",
                "Relationship",
                "Date of birth",
                "Age",
                "Gender",
                "Sum insured",
                "Issues",
            ],
            [
                [
                    m["row"],
                    m["employee_id"],
                    m["employee_name"],
                    m["member_name"],
                    m["relationship"],
                    m["date_of_birth"],
                    m["age"],
                    m["gender"],
                    m["sum_insured"],
                    "; ".join(m["issues"]),
                ]
                for m in data.get("members") or []
            ],
        )

    _add_table(
        workbook,
        "Checks",
        ["Result", "Check"],
        [[check["level"], check["message"]] for check in result.get("checks") or []],
    )
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
