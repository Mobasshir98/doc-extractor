import io

import pytest

import api.index as api_module
from extractor import llm
from extractor.limits import RateLimiter

RESULT = {
    "document_type": "invoice",
    "summary": "Invoice",
    "method": "text",
    "data": {
        "invoice_number": "INV-1",
        "supplier": {"name": "A", "address": None, "gstin": None},
        "line_items": [{"description": "=HYPERLINK(\"x\")", "hsn_sac": None, "quantity": 1, "unit_price": 5, "amount": 5}],
        "taxes": [],
    },
    "checks": [{"level": "ok", "field": "total", "message": "fine"}],
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api_module, "limiter", RateLimiter(hourly=100, daily=0))
    return api_module.app.test_client()


def _upload(client, data, name="file.pdf", **form):
    return client.post(
        "/api/extract",
        data={"file": (io.BytesIO(data), name), **form},
        content_type="multipart/form-data",
    )


def test_health_answers_with_the_model_name(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_a_request_without_a_file_is_refused(client):
    assert client.post("/api/extract").status_code == 400


def test_a_text_file_is_refused_with_the_accepted_types(client):
    response = _upload(client, b"just text", "notes.txt")
    assert response.status_code == 400
    assert "PDF" in response.json["message"]


def test_a_file_over_4_mb_is_refused(client):
    response = _upload(client, b"%PDF-" + b"0" * (5 * 1024 * 1024))
    assert response.status_code == 413
    assert response.json["message"] == "The file is larger than 4 MB."


def test_without_an_api_key_live_runs_say_they_are_switched_off(client, sample, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_client", None)
    response = _upload(client, sample("gst-invoice.pdf"))
    assert response.status_code == 503
    assert "switched off" in response.json["message"]


def test_a_visitor_over_the_hourly_limit_gets_429(client, sample, monkeypatch):
    monkeypatch.setattr(api_module, "limiter", RateLimiter(hourly=1, daily=0))
    monkeypatch.setattr(api_module, "extract_document", lambda data, name, kind: dict(RESULT))
    assert _upload(client, sample("gst-invoice.pdf")).status_code == 200
    assert _upload(client, sample("gst-invoice.pdf")).status_code == 429


def test_a_wrong_file_does_not_use_up_a_run(client, sample, monkeypatch):
    monkeypatch.setattr(api_module, "limiter", RateLimiter(hourly=1, daily=0))
    monkeypatch.setattr(api_module, "extract_document", lambda data, name, kind: dict(RESULT))
    _upload(client, b"just text", "notes.txt")
    assert _upload(client, sample("gst-invoice.pdf")).status_code == 200


def test_a_model_failure_gives_a_retry_message(client, sample, monkeypatch):
    def fail(*_):
        raise llm.LlmFailed()

    monkeypatch.setattr(api_module, "extract_document", fail)
    response = _upload(client, sample("gst-invoice.pdf"))
    assert response.status_code == 502


def test_a_used_up_free_quota_says_try_later(client, sample, monkeypatch):
    def busy(*_):
        raise llm.LlmBusy()

    monkeypatch.setattr(api_module, "extract_document", busy)
    response = _upload(client, sample("gst-invoice.pdf"))
    assert response.status_code == 429
    assert "free quota" in response.json["message"]


def test_export_gives_an_excel_file_where_formulas_stay_text(client):
    from openpyxl import load_workbook

    response = client.post("/api/export", json=RESULT)
    assert response.status_code == 200
    assert response.headers["Content-Disposition"].endswith("invoice.xlsx")
    workbook = load_workbook(io.BytesIO(response.data))
    assert workbook.sheetnames == ["Invoice", "Line items", "Taxes", "Checks"]
    assert workbook["Line items"]["B2"].value == "'=HYPERLINK(\"x\")"


def test_export_without_a_result_is_refused(client):
    assert client.post("/api/export", data="nope").status_code == 400
