from datetime import date

from extractor.checks import gstin_check_char, gstin_problem, invoice_checks, policy_checks


def _gstin(first_14):
    return first_14 + gstin_check_char(first_14)


def _invoice(**changes):
    invoice = {
        "invoice_number": "INV-1",
        "invoice_date": "2026-12-04",
        "due_date": "2027-01-03",
        "supplier": {"name": "A", "address": None, "gstin": _gstin("08AABCB1234F1Z")},
        "buyer": {"name": "B", "address": None, "gstin": _gstin("08AACCN5678K1Z")},
        "line_items": [
            {"description": "Chair", "hsn_sac": "9401", "quantity": 2, "unit_price": 500, "amount": 1000},
            {"description": "Desk", "hsn_sac": "9403", "quantity": 1, "unit_price": 2000, "amount": 2000},
        ],
        "subtotal": 3000,
        "taxes": [
            {"name": "CGST", "rate_percent": 9, "amount": 270},
            {"name": "SGST", "rate_percent": 9, "amount": 270},
        ],
        "total": 3540,
    }
    invoice.update(changes)
    return invoice


def _warnings(checks):
    return [check["message"] for check in checks if check["level"] == "warning"]


def test_an_invoice_that_adds_up_has_no_warnings():
    assert _warnings(invoice_checks(_invoice())) == []


def test_a_line_where_quantity_times_rate_is_wrong_is_flagged():
    lines = _invoice()["line_items"]
    lines[0]["amount"] = 1100
    warnings = _warnings(invoice_checks(_invoice(line_items=lines, subtotal=3100, total=3658)))
    assert any(message.startswith("Line 1: 2 × 500 = 1,000, but the invoice says 1,100") for message in warnings)


def test_a_total_that_does_not_match_subtotal_plus_tax_is_flagged():
    warnings = _warnings(invoice_checks(_invoice(total=3600)))
    assert warnings == ["Subtotal plus tax is 3,540, the total says 3,600"]


def test_paise_rounding_is_not_flagged():
    taxes = [{"name": "CGST", "rate_percent": 9, "amount": 270.4}, {"name": "SGST", "rate_percent": 9, "amount": 270.4}]
    assert _warnings(invoice_checks(_invoice(taxes=taxes, total=3540.8))) == []


def test_igst_between_two_parties_in_the_same_state_is_flagged():
    taxes = [{"name": "IGST", "rate_percent": 18, "amount": 540}]
    warnings = _warnings(invoice_checks(_invoice(taxes=taxes)))
    assert any("same state" in message for message in warnings)


def test_cgst_and_sgst_across_states_is_flagged():
    buyer = {"name": "B", "address": None, "gstin": _gstin("07AACCN5678K1Z")}
    warnings = _warnings(invoice_checks(_invoice(buyer=buyer)))
    assert any("different states" in message for message in warnings)


def test_a_gstin_with_a_typo_fails_the_checksum():
    good = _gstin("08AABCB1234F1Z")
    typo = good[:5] + ("C" if good[5] != "C" else "D") + good[6:]
    assert gstin_problem(good) is None
    assert "checksum" in gstin_problem(typo)
    assert "format" in gstin_problem("08ABC")


def test_a_due_date_before_the_invoice_date_is_flagged():
    assert "Due date is before the invoice date" in _warnings(invoice_checks(_invoice(due_date="2026-11-01")))


def test_missing_key_fields_are_reported():
    warnings = _warnings(invoice_checks(_invoice(invoice_number=None, total=None)))
    assert "Invoice number not found on the document" in warnings
    assert "Total not found on the document" in warnings


def _policy(**changes):
    policy = {
        "policy_number": "P-1",
        "start_date": "2026-11-15",
        "end_date": "2027-11-14",
        "sum_insured": 1000000,
        "net_premium": 28450,
        "tax_amount": 0,
        "total_premium": 28450,
        "members": [
            {"name": "Rohan", "relationship": "Self", "gender": "Male", "date_of_birth": "1988-06-18", "age": None},
            {"name": "Priya", "relationship": "Spouse", "gender": "Female", "date_of_birth": "1990-02-02", "age": None},
        ],
    }
    policy.update(changes)
    return policy


TODAY = date(2026, 12, 16)


def test_a_policy_that_adds_up_has_no_warnings():
    checks = policy_checks(_policy(), TODAY)
    assert _warnings(checks) == []
    assert any(check["message"] == "Policy period is 365 days" for check in checks)


def test_premium_that_does_not_add_up_is_flagged():
    warnings = _warnings(policy_checks(_policy(tax_amount=5121), TODAY))
    assert warnings == ["Net premium plus tax is 33,571, the total says 28,450"]


def test_an_expired_or_backwards_policy_is_flagged():
    assert "This policy has already expired" in _warnings(policy_checks(_policy(end_date="2026-11-30"), TODAY))
    assert "The policy ends before it starts" in _warnings(policy_checks(_policy(end_date="2026-01-01"), TODAY))


def test_a_member_without_a_date_of_birth_or_age_is_flagged():
    members = [{"name": "Kavya", "relationship": "Daughter", "gender": None, "date_of_birth": None, "age": None}]
    assert _warnings(policy_checks(_policy(members=members), TODAY)) == ["Kavya: no date of birth or age"]
