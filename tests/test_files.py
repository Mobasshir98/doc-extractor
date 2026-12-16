import io

import pymupdf
import pytest
from openpyxl import Workbook

from extractor.files import (
    UserError,
    column_letter,
    detect_kind,
    needs_vision,
    read_pdf_pages,
    read_sheets,
    sheet_preview,
)


def test_a_pdf_is_known_by_its_bytes_even_when_renamed(sample):
    kind = detect_kind(sample("gst-invoice.pdf"), "invoice.txt")
    assert (kind.kind, kind.mime) == ("pdf", "application/pdf")


def test_png_jpeg_and_xlsx_are_detected(sample):
    assert detect_kind(b"\x89PNG\r\n\x1a\nrest").mime == "image/png"
    assert detect_kind(sample("gst-invoice.jpg")).mime == "image/jpeg"
    assert detect_kind(sample("member-census.xlsx")).kind == "sheet"


def test_a_csv_needs_its_extension_and_random_bytes_are_refused():
    assert detect_kind(b"name,dob\nA,1990-01-01\n", "list.csv").mime == "csv"
    assert detect_kind(b"name,dob\n", "list.txt") is None
    assert detect_kind(b"PK\x03\x04 not really a zip") is None


def test_a_digital_pdf_is_read_from_its_text_layer(sample):
    pages, count = read_pdf_pages(sample("gst-invoice.pdf"))
    assert count == 1
    assert "BOS/2026-27/0412" in pages[0]
    assert not needs_vision(pages)


def test_a_scanned_pdf_has_no_text_layer_so_it_goes_to_vision(sample):
    pages, _ = read_pdf_pages(sample("scanned-invoice.pdf"))
    assert needs_vision(pages)


def test_a_broken_pdf_gives_a_message_not_a_crash():
    with pytest.raises(UserError):
        read_pdf_pages(b"%PDF-1.7 broken")


def test_a_password_protected_pdf_is_refused_with_a_clear_message():
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "secret")
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pw", owner_pw="pw")
    with pytest.raises(UserError, match="password"):
        read_pdf_pages(data)


def test_sheet_rows_keep_excel_row_numbers_across_blank_rows(sample):
    sheet = read_sheets(sample("member-census.xlsx"), "xlsx")[0]
    assert sheet.rows[3][1] == "Emp Code"
    assert all(value is None for value in sheet.rows[14])
    assert sheet.rows[15][3] == "Arjun Patel"


def test_hidden_sheets_are_left_out():
    workbook = Workbook()
    workbook.active.append(["visible"])
    hidden = workbook.create_sheet("Secret")
    hidden.append(["hidden"])
    hidden.sheet_state = "hidden"
    buffer = io.BytesIO()
    workbook.save(buffer)
    assert [s.name for s in read_sheets(buffer.getvalue(), "xlsx")] == ["Sheet"]


def test_the_preview_shows_row_numbers_and_column_letters(sample):
    sheet = read_sheets(sample("member-census.xlsx"), "xlsx")[0]
    preview = sheet_preview(sheet, rows=5)
    assert "| Row | A | B | C |" in preview
    assert "| 4 | S.No | Emp Code |" in preview
    assert "| 5 | 1 | AM1001 | Vikram Singh | Vikram Singh | SELF | 1984-03-12 |" in preview


def test_column_letters_go_past_z():
    assert [column_letter(i) for i in (0, 25, 26, 27, 701, 702)] == ["A", "Z", "AA", "AB", "ZZ", "AAA"]
