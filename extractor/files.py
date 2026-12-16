import base64
import csv
import io
import unicodedata
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime

import pymupdf
from openpyxl import load_workbook

from extractor import config


class UserError(Exception):
    """A problem with the upload itself, shown to the user as is."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


@dataclass
class FileKind:
    kind: str  # pdf, image or sheet
    mime: str


@dataclass
class Sheet:
    name: str
    rows: list = field(default_factory=list)


def detect_kind(data, filename=""):
    """File type from the bytes, not the name: a renamed file still goes the right way."""
    if data.startswith(b"%PDF-"):
        return FileKind("pdf", "application/pdf")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return FileKind("image", "image/png")
    if data.startswith(b"\xff\xd8\xff"):
        return FileKind("image", "image/jpeg")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return FileKind("image", "image/webp")
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                if "xl/workbook.xml" in archive.namelist():
                    return FileKind("sheet", "xlsx")
        except zipfile.BadZipFile:
            return None
        return None
    if filename.lower().endswith(".csv") and _decode_text(data) is not None:
        return FileKind("sheet", "csv")
    return None


def _decode_text(data):
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return None


# --- pdf -----------------------------------------------------------------------------


def read_pdf_pages(data):
    """Text layer of the first MAX_PDF_PAGES pages, and the page count."""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise UserError("This PDF is password protected. Remove the password and try again.")
            # pdf fonts often keep ligatures like ﬁ and ﬃ as one character, nfkc splits them back
            pages = [
                unicodedata.normalize("NFKC", doc[i].get_text("text"))
                for i in range(min(len(doc), config.MAX_PDF_PAGES))
            ]
            return pages, len(doc)
    except UserError:
        raise
    except Exception:
        raise UserError("This PDF could not be opened. It may be damaged.")


def _unreadable(text):
    # a font without a unicode map gives a text layer of control characters
    if not text:
        return False
    control = sum(1 for ch in text if ord(ch) < 32 and ch not in "\n\r\t\x0c")
    return control / len(text) > 0.2


def needs_vision(pages):
    """True when no page has a usable text layer, so only the page images can be read."""
    return not any(
        len(page.strip()) >= config.SCANNED_PAGE_CHARS and not _unreadable(page) for page in pages
    )


def pages_as_text(pages):
    parts = [f"--- Page {i} ---\n{text.strip()}" for i, text in enumerate(pages, start=1)]
    return "\n\n".join(parts)[: config.MAX_TEXT_CHARS]


def _data_url(png_bytes):
    return "data:image/png;base64," + base64.b64encode(png_bytes).decode()


def render_pdf_pages(data, count=config.MAX_VISION_PAGES):
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        images = []
        for page in list(doc)[:count]:
            zoom = config.VISION_WIDTH / page.rect.width
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
            images.append(_data_url(pixmap.tobytes("png")))
        return images


def image_as_data_url(data):
    """A photo straight from a phone can be 4000px wide, the model reads it just as well at half."""
    try:
        pixmap = pymupdf.Pixmap(data)
    except Exception:
        raise UserError("This image could not be opened.")
    if pixmap.alpha:
        pixmap = pymupdf.Pixmap(pixmap, 0)
    while max(pixmap.width, pixmap.height) > 2 * config.VISION_WIDTH:
        pixmap.shrink(1)
    return _data_url(pixmap.tobytes("png"))


# --- spreadsheets ----------------------------------------------------------------------


def _trim(rows):
    while rows and not any(_filled(value) for value in rows[-1]):
        rows.pop()
    width = max((i + 1 for row in rows for i, value in enumerate(row) if _filled(value)), default=0)
    return [list(row[:width]) + [None] * (width - len(row)) for row in rows]


def _filled(value):
    return value is not None and str(value).strip() != ""


def read_sheets(data, mime):
    if mime == "csv":
        text = _decode_text(data) or ""
        rows = list(csv.reader(io.StringIO(text)))[: config.MAX_SHEET_ROWS]
        rows = [[cell if cell.strip() else None for cell in row[: config.MAX_SHEET_COLUMNS]] for row in rows]
        return [Sheet("Sheet1", _trim(rows))]

    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception:
        raise UserError("This Excel file could not be opened. Save it as .xlsx and try again.")
    sheets = []
    try:
        for worksheet in workbook.worksheets:
            if worksheet.sheet_state != "visible":
                continue
            rows = []
            for row in worksheet.iter_rows(
                max_row=config.MAX_SHEET_ROWS, max_col=config.MAX_SHEET_COLUMNS, values_only=True
            ):
                rows.append(list(row))
            rows = _trim(rows)
            if rows:
                sheets.append(Sheet(worksheet.title, rows))
    finally:
        workbook.close()
    if not sheets:
        raise UserError("This spreadsheet is empty.")
    return sheets


def column_letter(index):
    """0 -> A, 25 -> Z, 26 -> AA"""
    letters = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def cell_text(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).replace("\n", " ").replace("|", "/").strip()


def sheet_preview(sheet, rows=config.MAPPING_PREVIEW_ROWS):
    """The first rows as a markdown table with excel row numbers and column letters,
    which is all the model needs to map the columns."""
    width = max((len(row) for row in sheet.rows), default=0)
    header = "| Row | " + " | ".join(column_letter(i) for i in range(width)) + " |"
    divider = "|" + "---|" * (width + 1)
    lines = [f'Sheet "{sheet.name}" ({len(sheet.rows)} rows)', header, divider]
    for number, row in enumerate(sheet.rows[:rows], start=1):
        cells = [cell_text(value) for value in row] + [""] * (width - len(row))
        lines.append(f"| {number} | " + " | ".join(cells) + " |")
    return "\n".join(lines)
