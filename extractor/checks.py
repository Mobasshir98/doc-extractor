"""Checks that run on the model's output in plain code. The model copies what the document says;
these say whether the document adds up."""

import re
from datetime import date

from extractor.normalize import format_amount, normalize_relationship, parse_date

GSTIN_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN_PATTERN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")


def ok(field, message):
    return {"level": "ok", "field": field, "message": message}


def warning(field, message):
    return {"level": "warning", "field": field, "message": message}


def _close(a, b, tolerance=1.0):
    return abs(a - b) <= max(tolerance, abs(b) * 0.0005)


def gstin_check_char(first_14):
    """The 15th character of a GSTIN, a mod 36 checksum of the first 14."""
    total = 0
    for i, char in enumerate(first_14):
        product = GSTIN_CHARS.index(char) * (2 if i % 2 else 1)
        total += product // 36 + product % 36
    return GSTIN_CHARS[(36 - total % 36) % 36]


def gstin_problem(gstin):
    """None for a valid GSTIN, else what is wrong with it."""
    value = gstin.replace(" ", "").upper()
    if not GSTIN_PATTERN.fullmatch(value):
        return "is not in the 15 character GSTIN format"
    if not 1 <= int(value[:2]) <= 38 and value[:2] not in ("97", "99"):
        return "starts with an unknown state code"
    if gstin_check_char(value[:14]) != value[14]:
        return "fails the GSTIN checksum, likely a typo"
    return None


def invoice_checks(invoice):
    checks = []
    lines = invoice.get("line_items") or []
    taxes = invoice.get("taxes") or []

    for field, label in (("invoice_number", "Invoice number"), ("invoice_date", "Invoice date"), ("total", "Total")):
        if invoice.get(field) in (None, ""):
            checks.append(warning(field, f"{label} not found on the document"))

    mismatched = 0
    for number, line in enumerate(lines, start=1):
        qty, price, amount = line.get("quantity"), line.get("unit_price"), line.get("amount")
        if qty is None or price is None or amount is None:
            continue
        expected = qty * price
        if not _close(expected, amount):
            mismatched += 1
            checks.append(
                warning(
                    f"line_items.{number - 1}.amount",
                    f"Line {number}: {format_amount(qty)} × {format_amount(price)} = "
                    f"{format_amount(expected)}, but the invoice says {format_amount(amount)}",
                )
            )
    if lines and not mismatched:
        checks.append(ok("line_items", f"All {len(lines)} line amounts match quantity × rate"))

    amounts = [line["amount"] for line in lines if line.get("amount") is not None]
    subtotal = invoice.get("subtotal")
    if subtotal is not None and amounts:
        if _close(sum(amounts), subtotal):
            checks.append(ok("subtotal", f"Line amounts add up to the subtotal ({format_amount(subtotal)})"))
        else:
            checks.append(
                warning(
                    "subtotal",
                    f"Line amounts add up to {format_amount(sum(amounts))}, "
                    f"the subtotal says {format_amount(subtotal)}",
                )
            )

    if subtotal is not None:
        for tax in taxes:
            rate, amount = tax.get("rate_percent"), tax.get("amount")
            if rate is None or amount is None:
                continue
            expected = subtotal * rate / 100
            if not _close(expected, amount):
                checks.append(
                    warning(
                        "taxes",
                        f"{tax['name']} at {format_amount(rate)}% of {format_amount(subtotal)} is "
                        f"{format_amount(expected)}, the invoice says {format_amount(amount)}",
                    )
                )

    tax_amounts = [tax["amount"] for tax in taxes if tax.get("amount") is not None]
    total = invoice.get("total")
    if subtotal is not None and total is not None:
        expected = subtotal + sum(tax_amounts)
        if _close(expected, total):
            checks.append(ok("total", f"Subtotal plus tax equals the total ({format_amount(total)})"))
        else:
            checks.append(
                warning(
                    "total",
                    f"Subtotal plus tax is {format_amount(expected)}, the total says {format_amount(total)}",
                )
            )

    checks.extend(_gst_checks(invoice, taxes))

    issued = parse_date(invoice.get("invoice_date"), "YMD")
    due = parse_date(invoice.get("due_date"), "YMD")
    if issued and due and due < issued:
        checks.append(warning("due_date", "Due date is before the invoice date"))
    return checks


def _gst_checks(invoice, taxes):
    checks = []
    states = {}
    for side in ("supplier", "buyer"):
        gstin = ((invoice.get(side) or {}).get("gstin") or "").strip()
        if not gstin:
            continue
        problem = gstin_problem(gstin)
        if problem:
            checks.append(warning(f"{side}.gstin", f"{side.capitalize()} GSTIN {gstin} {problem}"))
        else:
            checks.append(ok(f"{side}.gstin", f"{side.capitalize()} GSTIN {gstin} is valid"))
            states[side] = gstin[:2]

    names = {re.sub(r"[^A-Z]", "", (tax.get("name") or "").upper()) for tax in taxes}
    local = bool(names & {"CGST", "SGST", "UTGST"})
    if local and "IGST" in names:
        checks.append(warning("taxes", "The invoice charges IGST and CGST/SGST together"))
    if len(states) == 2:
        same_state = states["supplier"] == states["buyer"]
        if same_state and "IGST" in names:
            checks.append(warning("taxes", "Supplier and buyer are in the same state, so CGST + SGST was expected, not IGST"))
        elif not same_state and local:
            checks.append(warning("taxes", "Supplier and buyer are in different states, so IGST was expected, not CGST + SGST"))
        elif names & {"IGST", "CGST", "SGST", "UTGST"}:
            kind = "CGST + SGST" if same_state else "IGST"
            checks.append(ok("taxes", f"{kind} is right for a supply {'within one state' if same_state else 'between states'}"))
    return checks


def policy_checks(policy, today=None):
    today = today or date.today()
    checks = []
    for field, label in (("policy_number", "Policy number"), ("start_date", "Start date"), ("end_date", "End date")):
        if policy.get(field) in (None, ""):
            checks.append(warning(field, f"{label} not found on the document"))

    start = parse_date(policy.get("start_date"), "YMD")
    end = parse_date(policy.get("end_date"), "YMD")
    if start and end:
        if end <= start:
            checks.append(warning("end_date", "The policy ends before it starts"))
        else:
            days = (end - start).days + 1
            checks.append(ok("end_date", f"Policy period is {days} days"))
            if end < today:
                checks.append(warning("end_date", "This policy has already expired"))

    net, tax, total = policy.get("net_premium"), policy.get("tax_amount"), policy.get("total_premium")
    if net is not None and total is not None:
        expected = net + (tax or 0)
        if _close(expected, total):
            checks.append(ok("total_premium", f"Net premium plus tax equals the total ({format_amount(total)})"))
        else:
            checks.append(
                warning(
                    "total_premium",
                    f"Net premium plus tax is {format_amount(expected)}, the total says {format_amount(total)}",
                )
            )

    members = policy.get("members") or []
    seen = set()
    for number, member in enumerate(members, start=1):
        name = member.get("name") or f"Member {number}"
        if member.get("relationship") and not normalize_relationship(member["relationship"]):
            checks.append(warning(f"members.{number - 1}.relationship", f"{name}: relationship “{member['relationship']}” is not a standard one"))
        if not member.get("date_of_birth") and member.get("age") is None:
            checks.append(warning(f"members.{number - 1}.date_of_birth", f"{name}: no date of birth or age"))
        key = name.lower()
        if key in seen:
            checks.append(warning(f"members.{number - 1}.name", f"{name} is listed twice"))
        seen.add(key)
    if members and not any(c["field"].startswith("members.") for c in checks):
        checks.append(ok("members", f"All {len(members)} insured members have a relationship and a date of birth"))

    if policy.get("sum_insured") in (None, 0):
        checks.append(warning("sum_insured", "Sum insured not found on the document"))
    return checks
