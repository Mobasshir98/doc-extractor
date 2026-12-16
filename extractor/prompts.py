EXTRACT_PROMPT = """You read business documents and return their data in the given JSON schema.

Rules:
- Copy every value as printed. Never correct, recompute or round a number, even when the
  document's own arithmetic looks wrong. Separate checks run on your output.
- Amounts are plain numbers: no currency symbol, no thousands separators (1,58,700.00 is 158700).
- Dates are YYYY-MM-DD. Read numeric dates day first (28/11/2026 is 2026-11-28) unless the
  document clearly writes them month first.
- Use null for anything the document does not state. Do not guess.
- document_type: "invoice" for tax invoices and bills, "insurance_policy" for policy schedules
  and certificates of insurance, "other" for anything else. Fill only the object that matches
  it and set the other to null. For "other", set both to null.
- Invoice: every line item, in order. Taxes as printed, one entry per tax (CGST and SGST are
  two entries). subtotal is the taxable value before tax.
- Policy: members are the insured persons listed. benefits are the coverage limits listed,
  each with a short name and the limit as printed.
"""

CENSUS_PROMPT = """You map a spreadsheet of insured members (an employee census) to fixed fields.

You get the first rows of each sheet, with Excel row numbers and column letters. Pick the sheet
that holds the member list and the row that holds its column headers. For each field, give the
letter of the column that holds it, or null when no column does:
- employee_id: employee code or id
- employee_name: the employee the member belongs to
- member_name: the insured person on that row
- relationship: the member's relation to the employee
- date_of_birth
- gender
- sum_insured

date_order says how numeric dates in the date of birth column are written: DMY for 21/07/1987,
MDY for 07/21/1987, YMD for 1987-07-21. When the column only holds real date cells, use DMY.
"""


def extract_request(expected_type):
    if expected_type == "invoice":
        return "This should be an invoice. Extract it."
    if expected_type == "insurance_policy":
        return "This should be an insurance policy. Extract it."
    return "Work out what this document is and extract it."
