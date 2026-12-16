from time import monotonic

from extractor import llm
from extractor.census import build_census, census_checks
from extractor.checks import invoice_checks, policy_checks
from extractor.files import (
    UserError,
    cell_text,
    detect_kind,
    image_as_data_url,
    needs_vision,
    pages_as_text,
    read_pdf_pages,
    read_sheets,
    render_pdf_pages,
    sheet_preview,
)
from extractor.log import log_info
from extractor.normalize import age_on, parse_date
from extractor.prompts import CENSUS_PROMPT, EXTRACT_PROMPT, extract_request
from extractor.schemas import CensusMapping, Extraction

DOC_TYPES = ("auto", "invoice", "insurance_policy", "census")


def extract_document(data, filename="", doc_type="auto"):
    if doc_type not in DOC_TYPES:
        raise UserError("Unknown document type.")
    if not data:
        raise UserError("The file is empty.")
    kind = detect_kind(data, filename)
    if kind is None:
        raise UserError("Upload a PDF, a photo or scan (PNG, JPG, WebP), or an Excel or CSV file.")

    started = monotonic()
    if kind.kind == "sheet":
        if doc_type not in ("auto", "census"):
            raise UserError("Spreadsheets are read as member lists (census) in this demo.")
        result = _extract_census(data, kind.mime)
    else:
        if doc_type == "census":
            raise UserError("A member census has to be an Excel or CSV file.")
        result = _extract_document(data, kind, doc_type)

    result["model"] = llm.model_name()
    result["time_ms"] = round((monotonic() - started) * 1000)
    result["file"] = {"name": filename, "kind": kind.kind, "mime": kind.mime, "bytes": len(data)}
    log_info(
        "extracted",
        {
            "type": result["document_type"],
            "method": result["method"],
            "ms": result["time_ms"],
            "warnings": sum(1 for check in result["checks"] if check["level"] == "warning"),
        },
    )
    return result


def _extract_document(data, kind, doc_type):
    if kind.kind == "pdf":
        pages, page_count = read_pdf_pages(data)
        if needs_vision(pages):
            method = "vision"
            images = render_pdf_pages(data)
        else:
            method = "text"
            text = pages_as_text(pages)
    else:
        method, page_count = "vision", 1
        images = [image_as_data_url(data)]

    request = extract_request(doc_type)
    if method == "text":
        content = f"{request}\n\n{text}"
        pages_read = len(pages)
    else:
        content = [{"type": "text", "text": request}]
        content += [{"type": "image_url", "image_url": {"url": url, "detail": "high"}} for url in images]
        pages_read = len(images)

    extraction, usage = llm.parse(
        [{"role": "system", "content": EXTRACT_PROMPT}, {"role": "user", "content": content}],
        Extraction,
    )
    found = extraction.model_dump()
    if found["document_type"] == "invoice" and found["invoice"]:
        data_out, checks = found["invoice"], invoice_checks(found["invoice"])
    elif found["document_type"] == "insurance_policy" and found["policy"]:
        _fill_ages(found["policy"])
        data_out, checks = found["policy"], policy_checks(found["policy"])
    else:
        found["document_type"] = "other"
        data_out = None
        checks = [
            {
                "level": "warning",
                "field": "document_type",
                "message": "This demo reads invoices, insurance policies and member lists. "
                "This document looks like something else.",
            }
        ]
    if doc_type not in ("auto", found["document_type"]) and found["document_type"] != "other":
        checks.insert(
            0,
            {
                "level": "info",
                "field": "document_type",
                "message": f"You picked {doc_type.replace('_', ' ')}, but this reads as {found['document_type'].replace('_', ' ')}.",
            },
        )

    return {
        "document_type": found["document_type"],
        "summary": found["summary"],
        "method": method,
        "pages": {"total": page_count, "read": pages_read},
        "usage": usage,
        "data": data_out,
        "checks": checks,
    }


def _fill_ages(policy):
    """Schedules often print only the date of birth. Fills the age at the policy start,
    which is the age insurers price on."""
    start = parse_date(policy.get("start_date"))
    for member in policy["members"]:
        born = parse_date(member.get("date_of_birth"))
        if member.get("age") is None and born and start:
            member["age"] = age_on(born, start)


def _extract_census(data, mime):
    sheets = read_sheets(data, mime)
    previews = "\n\n".join(sheet_preview(sheet) for sheet in sheets[:5])
    mapping, usage = llm.parse(
        [{"role": "system", "content": CENSUS_PROMPT}, {"role": "user", "content": previews}],
        CensusMapping,
    )
    census = build_census(sheets, mapping)
    sheet = next(s for s in sheets if s.name == census["sheet"])
    return {
        "document_type": "census",
        "summary": f"Member census, sheet “{census['sheet']}”",
        "method": "sheet",
        "pages": {"total": len(sheets), "read": 1},
        "usage": usage,
        "data": census,
        "checks": census_checks(census),
        # the raw sheet as it was uploaded, so the page can show it next to the clean list
        "source_rows": [[cell_text(value) for value in row] for row in sheet.rows[:200]],
    }
