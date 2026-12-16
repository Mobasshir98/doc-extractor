"""The pipeline with the model stubbed out: what it sends, and what it does with the answer."""

import pytest

from extractor import pipeline
from extractor.checks import gstin_check_char
from extractor.files import UserError
from extractor.schemas import CensusColumns, CensusMapping, Extraction


def _gstin(first_14):
    return first_14 + gstin_check_char(first_14)


SCANNED_INVOICE = {
    "document_type": "invoice",
    "summary": "Tax invoice from Lantern Events & Catering",
    "policy": None,
    "invoice": {
        "invoice_number": "LEC/1189",
        "invoice_date": "2026-11-28",
        "due_date": "2026-12-13",
        "currency": "INR",
        "place_of_supply": "Rajasthan (08)",
        "supplier": {"name": "Lantern Events & Catering", "address": None, "gstin": _gstin("07AAFFL4321M1Z")},
        "buyer": {"name": "Bluepeak Labs LLP", "address": None, "gstin": _gstin("08AAJFB9876Q1Z")},
        "line_items": [
            {"description": "Lunch", "hsn_sac": "9963", "quantity": 85, "unit_price": 650, "amount": 55250},
            {"description": "Snacks", "hsn_sac": "9963", "quantity": 85, "unit_price": 220, "amount": 17800},
            {"description": "Sound", "hsn_sac": "9973", "quantity": 2, "unit_price": 4500, "amount": 9000},
            {"description": "Decor", "hsn_sac": "9985", "quantity": 1, "unit_price": 12000, "amount": 12000},
        ],
        "subtotal": 94050,
        "taxes": [{"name": "IGST", "rate_percent": 18, "amount": 16929}],
        "total": 110979,
        "amount_in_words": None,
    },
}


@pytest.fixture
def model(monkeypatch):
    """Stands in for the OpenAI call: records the messages, returns the canned answer."""
    calls = []

    def answer(value):
        def parse(messages, schema):
            calls.append({"messages": messages, "schema": schema})
            return schema.model_validate(value), {"input_tokens": 10, "output_tokens": 5}

        monkeypatch.setattr(pipeline.llm, "parse", parse)
        return calls

    return answer


def test_a_scanned_invoice_goes_to_the_model_as_page_images(sample, model):
    calls = model(SCANNED_INVOICE)
    result = pipeline.extract_document(sample("scanned-invoice.pdf"), "scan.pdf")
    content = calls[0]["messages"][1]["content"]
    assert result["method"] == "vision"
    assert [part["type"] for part in content] == ["text", "image_url"]
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_the_wrong_line_on_the_scanned_invoice_is_the_only_warning(sample, model):
    model(SCANNED_INVOICE)
    result = pipeline.extract_document(sample("scanned-invoice.pdf"), "scan.pdf")
    warnings = [check["message"] for check in result["checks"] if check["level"] == "warning"]
    assert warnings == ["Line 2: 85 × 220 = 18,700, but the invoice says 17,800"]
    assert result["document_type"] == "invoice"
    assert result["usage"] == {"input_tokens": 10, "output_tokens": 5}


def test_a_digital_pdf_goes_to_the_model_as_text(sample, model):
    calls = model(SCANNED_INVOICE)
    result = pipeline.extract_document(sample("gst-invoice.pdf"), "invoice.pdf", "invoice")
    content = calls[0]["messages"][1]["content"]
    assert result["method"] == "text"
    assert isinstance(content, str)
    assert content.startswith("This should be an invoice.")
    assert "--- Page 1 ---" in content and "Nimbus Cloud Pvt. Ltd." in content


def test_something_that_is_not_an_invoice_or_policy_says_so(sample, model):
    model({"document_type": "other", "summary": "A menu", "invoice": None, "policy": None})
    result = pipeline.extract_document(sample("gst-invoice.jpg"), "menu.jpg")
    assert result["document_type"] == "other"
    assert result["data"] is None
    assert result["checks"][0]["level"] == "warning"


def test_policy_ages_are_worked_out_at_the_policy_start(sample, model):
    def member(name, relationship, born):
        return {"name": name, "relationship": relationship, "gender": None, "date_of_birth": born, "age": None}

    policy = {
        "insurer": "Lotus Shield", "policy_number": "LS/1", "product": None, "policy_type": None,
        "policy_holder": "Rohan Mehta", "start_date": "2026-11-15", "end_date": "2027-11-14",
        "sum_insured": 1000000, "net_premium": 28450, "tax_amount": 0, "total_premium": 28450,
        "nominee": None, "benefits": [],
        "members": [member("Rohan Mehta", "Self", "1988-06-18"), member("Kavya Mehta", "Daughter", "2022-01-25")],
    }
    model({"document_type": "insurance_policy", "summary": "Policy", "invoice": None, "policy": policy})
    result = pipeline.extract_document(sample("health-policy.pdf"), "policy.pdf")
    assert [m["age"] for m in result["data"]["members"]] == [38, 4]


def test_picking_the_wrong_type_adds_a_note(sample, model):
    model(SCANNED_INVOICE)
    result = pipeline.extract_document(sample("scanned-invoice.pdf"), "scan.pdf", "insurance_policy")
    assert result["checks"][0]["level"] == "info"
    assert "reads as invoice" in result["checks"][0]["message"]


def test_a_census_sends_only_the_first_rows_and_reads_every_row_in_code(sample, model):
    mapping = CensusMapping(
        sheet="Census",
        header_row=4,
        columns=CensusColumns(
            employee_id="B", employee_name="C", member_name="D", relationship="E",
            date_of_birth="F", gender="G", sum_insured="H",
        ),
        date_order="DMY",
    )
    calls = model(mapping.model_dump())
    result = pipeline.extract_document(sample("member-census.xlsx"), "census.xlsx")
    prompt = calls[0]["messages"][1]["content"]
    assert "| 15 |" in prompt and "| 16 |" not in prompt
    assert len(result["data"]["members"]) == 27
    assert result["source_rows"][3][1] == "Emp Code"


def test_wrong_files_and_wrong_types_are_refused_before_the_model(sample, model):
    calls = model(SCANNED_INVOICE)
    with pytest.raises(UserError):
        pipeline.extract_document(b"hello", "notes.txt")
    with pytest.raises(UserError):
        pipeline.extract_document(sample("member-census.xlsx"), "c.xlsx", "invoice")
    with pytest.raises(UserError):
        pipeline.extract_document(sample("gst-invoice.pdf"), "i.pdf", "census")
    assert calls == []


def test_the_schema_the_model_fills_has_every_field_required():
    # strict structured outputs need every key listed, optional ones as nullable
    schema = Extraction.model_json_schema()
    assert set(schema["required"]) == {"document_type", "summary", "invoice", "policy"}
