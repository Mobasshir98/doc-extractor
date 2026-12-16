"""Builds the sample documents in public/samples.

Every name, number and company here is made up. The scanned invoice has one line
where quantity x rate does not match the printed amount, on purpose: the checks
should catch it.

    .venv/Scripts/python scripts/make_samples.py
"""

import io
import random
import sys
from datetime import date, datetime
from pathlib import Path

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageFilter

# run as a script, so the repo root is not on the path by itself
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from extractor.checks import gstin_check_char  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "public" / "samples"

A4 = pymupdf.paper_rect("a4")


def gstin(first_14):
    return first_14 + gstin_check_char(first_14)


MARGIN = 40

CSS = """
* { font-family: sans-serif; }
body { font-size: 9.5pt; color: #222; }
h1 { font-size: 15pt; margin: 0 0 2px 0; }
h2 { font-size: 10.5pt; margin: 14px 0 4px 0; }
.muted { color: #666; }
.right { text-align: right; }
table { border-collapse: collapse; width: 100%; }
th { background-color: #eeeeee; text-align: left; }
th, td { border: 0.5px solid #999; padding: 3px 5px; }
.plain td { border: none; padding: 1px 5px 1px 0; }
.total td { font-weight: bold; }
"""


def money(value):
    """Indian grouping, 158700 -> 1,58,700.00"""
    whole, paise = f"{value:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return f"{whole}.{paise}"


def html_to_pdf(html):
    story = pymupdf.Story(html=html, user_css=CSS)
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    where = A4 + (MARGIN, MARGIN, -MARGIN, -MARGIN)
    more = True
    while more:
        device = writer.begin_page(A4)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()


def invoice_html(inv):
    rows = []
    for i, line in enumerate(inv["lines"], start=1):
        amount = line.get("printed", line["qty"] * line["rate"])
        rows.append(
            f"<tr><td>{i}</td><td>{line['item']}</td><td>{line['code']}</td>"
            f"<td class='right'>{line['qty']}</td><td class='right'>{money(line['rate'])}</td>"
            f"<td class='right'>{money(amount)}</td></tr>"
        )
    subtotal = sum(line.get("printed", line["qty"] * line["rate"]) for line in inv["lines"])
    tax_rows = []
    tax_total = 0
    for name, rate in inv["taxes"]:
        amount = round(subtotal * rate / 100, 2)
        tax_total += amount
        tax_rows.append(
            f"<tr><td colspan='5' class='right'>{name} @ {rate}%</td>"
            f"<td class='right'>{money(amount)}</td></tr>"
        )
    total = subtotal + tax_total
    seller, buyer = inv["seller"], inv["buyer"]
    return f"""
<h1>TAX INVOICE</h1>
<p class="muted">Original for recipient</p>
<table class="plain">
<tr><td><b>{seller['name']}</b><br/>{seller['address']}<br/>GSTIN: {seller['gstin']}<br/>{seller['contact']}</td>
<td class="right">Invoice No: <b>{inv['number']}</b><br/>Invoice Date: {inv['date']}<br/>
Due Date: {inv['due']}<br/>Place of Supply: {inv['place']}</td></tr>
</table>
<h2>Bill To</h2>
<p><b>{buyer['name']}</b><br/>{buyer['address']}<br/>GSTIN: {buyer['gstin']}</p>
<table>
<tr><th>#</th><th>Description</th><th>HSN/SAC</th><th class="right">Qty</th>
<th class="right">Rate (INR)</th><th class="right">Amount (INR)</th></tr>
{''.join(rows)}
<tr><td colspan="5" class="right">Taxable value</td><td class="right">{money(subtotal)}</td></tr>
{''.join(tax_rows)}
<tr class="total"><td colspan="5" class="right">Total (INR)</td><td class="right">{money(total)}</td></tr>
</table>
<p>Amount in words: {inv['words']}</p>
<h2>Bank details</h2>
<p>{inv['bank']}</p>
<h2>Terms</h2>
<p class="muted">{inv['terms']}</p>
<p class="right"><br/>For {seller['name']}<br/><br/><br/>Authorised Signatory</p>
"""


GST_INVOICE = {
    "number": "BOS/2026-27/0412",
    "date": "04-Dec-2026",
    "due": "03-Jan-2027",
    "place": "Rajasthan (08)",
    "seller": {
        "name": "Brightline Office Supplies Pvt. Ltd.",
        "address": "Plot 17, Industrial Area, Malviya Nagar, Jaipur 302017",
        "gstin": gstin("08AABCB1234F1Z"),
        "contact": "accounts@brightline.example | +91 141 400 1122",
    },
    "buyer": {
        "name": "Nimbus Cloud Pvt. Ltd.",
        "address": "4th Floor, Tonk Road, Jaipur 302015",
        "gstin": gstin("08AACCN5678K1Z"),
    },
    "lines": [
        {"item": "Wireless keyboard and mouse set", "code": "8471", "qty": 12, "rate": 2150},
        {"item": "24 inch IPS monitor", "code": "8528", "qty": 6, "rate": 11900},
        {"item": "Aluminium laptop stand", "code": "7616", "qty": 12, "rate": 1350},
        {"item": "USB-C docking station", "code": "8471", "qty": 6, "rate": 6800},
        {"item": "Installation and setup", "code": "9987", "qty": 1, "rate": 4500},
    ],
    "taxes": [("CGST", 9), ("SGST", 9)],
    "words": "Rupees One Lakh Eighty Seven Thousand Two Hundred Sixty Six Only",
    "bank": "Brightline Office Supplies Pvt. Ltd., Example Bank, A/c 001234567890, IFSC EXMP0000123",
    "terms": "Payment within 30 days. Goods once sold will be replaced only against manufacturing defects.",
}

SCANNED_INVOICE = {
    "number": "LEC/1189",
    "date": "28/11/2026",
    "due": "13/12/2026",
    "place": "Rajasthan (08)",
    "seller": {
        "name": "Lantern Events & Catering",
        "address": "B-42, Okhla Phase II, New Delhi 110020",
        "gstin": gstin("07AAFFL4321M1Z"),
        "contact": "billing@lantern.example",
    },
    "buyer": {
        "name": "Bluepeak Labs LLP",
        "address": "Sikar Road, Jaipur 302013",
        "gstin": gstin("08AAJFB9876Q1Z"),
    },
    "lines": [
        {"item": "Team offsite lunch buffet (per plate)", "code": "9963", "qty": 85, "rate": 650},
        # 85 x 220 is 18,700, the invoice prints 17,800
        {"item": "Evening snacks (per plate)", "code": "9963", "qty": 85, "rate": 220, "printed": 17800},
        {"item": "Sound system rental (per day)", "code": "9973", "qty": 2, "rate": 4500},
        {"item": "Decor and venue setup", "code": "9985", "qty": 1, "rate": 12000},
    ],
    "taxes": [("IGST", 18)],
    "words": "Rupees One Lakh Ten Thousand Nine Hundred Seventy Nine Only",
    "bank": "Lantern Events & Catering, Example Bank, A/c 009876543210, IFSC EXMP0000456",
    "terms": "Interest at 18% p.a. on payments after the due date.",
}

POLICY_HTML = """
<h1>Lotus Shield General Insurance Ltd.</h1>
<p class="muted">SAMPLE DOCUMENT. Not a real policy.</p>
<h2>Policy Schedule: Family Floater Health Insurance</h2>
<table>
<tr><td>Policy Number</td><td><b>LS/HF/2026/0045821</b></td><td>Plan</td><td>Family Floater Gold</td></tr>
<tr><td>Policy Holder</td><td>Rohan Mehta</td><td>Policy Type</td><td>New</td></tr>
<tr><td>Address</td><td colspan="3">C-14, Vaishali Nagar, Jaipur, Rajasthan 302021</td></tr>
<tr><td>Period of Insurance</td><td colspan="3">From 00:00 hrs of 15/11/2026 to midnight of 14/11/2027</td></tr>
<tr><td>Sum Insured (floater)</td><td>INR 10,00,000</td><td>Cumulative Bonus</td><td>Nil</td></tr>
<tr><td>Nominee</td><td>Priya Mehta (Spouse)</td><td>Intermediary</td><td>Direct</td></tr>
</table>
<h2>Insured Persons</h2>
<table>
<tr><th>#</th><th>Name</th><th>Relationship</th><th>Gender</th><th>Date of Birth</th><th>Pre-existing disease</th></tr>
<tr><td>1</td><td>Rohan Mehta</td><td>Self</td><td>Male</td><td>18/06/1988</td><td>None declared</td></tr>
<tr><td>2</td><td>Priya Mehta</td><td>Spouse</td><td>Female</td><td>02/02/1990</td><td>None declared</td></tr>
<tr><td>3</td><td>Aarav Mehta</td><td>Son</td><td>Male</td><td>11/09/2018</td><td>None declared</td></tr>
<tr><td>4</td><td>Kavya Mehta</td><td>Daughter</td><td>Female</td><td>25/01/2022</td><td>None declared</td></tr>
</table>
<h2>Premium Details</h2>
<table>
<tr><td>Net Premium</td><td class="right">INR 28,450.00</td></tr>
<tr><td>GST (individual health insurance, exempt)</td><td class="right">INR 0.00</td></tr>
<tr class="total"><td>Total Premium</td><td class="right">INR 28,450.00</td></tr>
</table>
<p class="muted">Premium received vide online payment ref. PAY7781203 on 14/11/2026.</p>
<h2>Key Benefits</h2>
<table>
<tr><th>Benefit</th><th>Limit</th></tr>
<tr><td>In-patient hospitalisation</td><td>Up to sum insured</td></tr>
<tr><td>Room rent</td><td>Single private room</td></tr>
<tr><td>Pre and post hospitalisation</td><td>60 days / 180 days</td></tr>
<tr><td>Day care procedures</td><td>All listed procedures</td></tr>
<tr><td>Restoration of sum insured</td><td>100% once a year</td></tr>
<tr><td>Co-payment</td><td>None</td></tr>
<tr><td>Ambulance</td><td>INR 5,000 per hospitalisation</td></tr>
</table>
<h2>Waiting Periods</h2>
<p>Initial waiting period 30 days (accidents excluded). Specified illnesses 24 months.
Pre-existing diseases 36 months.</p>
<h2>Important Exclusions (summary)</h2>
<p>Cosmetic or aesthetic treatment unless needed after an accident; treatment outside India;
self-inflicted injury; war and nuclear perils; experimental treatment; spectacles, contact
lenses and hearing aids; maternity expenses unless covered by an add-on. Please read the policy
wording for the full list of exclusions and conditions.</p>
<h2>Claims</h2>
<p>Cashless claims at network hospitals through our in-house claims team. Intimate a planned
admission 48 hours in advance and an emergency admission within 24 hours. Helpline
1800 000 0000 (sample).</p>
<h2>Grievances</h2>
<p>Write to care@lotusshield.example. If not resolved within 14 days you may approach the
Insurance Ombudsman. This schedule should be read with the policy wording, proposal form and
any endorsements, which together form the contract of insurance.</p>
<p class="right"><br/>For Lotus Shield General Insurance Ltd.<br/><br/>Authorised Signatory</p>
"""


def scanned_pdf(pdf_bytes, seed=7):
    """Renders the pages to grey images with a slight tilt and noise, then rebuilds an
    image-only pdf, so there is no text layer and only the vision path can read it."""
    random.seed(seed)
    source = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    out = pymupdf.open()
    for page in source:
        pix = page.get_pixmap(dpi=140, colorspace=pymupdf.csGRAY)
        image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        image = image.rotate(0.8, resample=Image.BICUBIC, expand=False, fillcolor=245)
        pixels = image.load()
        for _ in range(image.width * image.height // 90):
            x, y = random.randrange(image.width), random.randrange(image.height)
            pixels[x, y] = random.choice((90, 140, 200))
        image = image.filter(ImageFilter.GaussianBlur(0.6))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=55)
        new_page = out.new_page(width=page.rect.width, height=page.rect.height)
        new_page.insert_image(new_page.rect, stream=buffer.getvalue())
    return out.tobytes(deflate=True)


CENSUS_ROWS = [
    # emp code, employee, member, relation, dob, gender, sum insured, remarks
    ("AM1001", "Vikram Singh", "Vikram Singh", "SELF", date(1984, 3, 12), "M", 300000, ""),
    ("AM1001", "Vikram Singh", "Sunita Singh", "Wife", "21/07/1987", "F", 300000, ""),
    ("AM1001", "Vikram Singh", "Arjun Singh", "Son", "05-08-2012", "M", 300000, ""),
    ("AM1002", "Neha Gupta", "Neha Gupta", "Employee", "1991-11-02", "Female", "3,00,000", ""),
    ("AM1002", "Neha Gupta", "Rahul Gupta", "Husband", date(1989, 1, 30), "Male", "3,00,000", ""),
    ("AM1003", "Daniel Dsouza", "Daniel Dsouza", "Self", "14-Feb-1993", "m", "3L", ""),
    ("AM1003", "Daniel Dsouza", "Maria Dsouza", "Mother", "09/10/1961", "f", "3L", ""),
    ("AM1003", "Daniel Dsouza", "Joseph Dsouza", "Father", "", "M", "3L", "DOB to be shared"),
    ("AM1004", "Meera Iyer", "Meera Iyer", "SELF", date(1995, 6, 18), "F", 500000, ""),
    ("AM1004", "Meera Iyer", "Karthik Iyer", "Spose", date(1994, 12, 5), "M", 500000, ""),
    None,
    ("AM1005", "Arjun Patel", "Arjun Patel", "Self", "03/04/1990", "Male", "5 Lakhs", ""),
    ("AM1005", "Arjun Patel", "Kavita Patel", "Wife", "17/09/1992", "Female", "5 Lakhs", ""),
    ("AM1005", "Arjun Patel", "Ishaan Patel", "Son", "22/01/2019", "Male", "5 Lakhs", ""),
    ("AM1005", "Arjun Patel", "Ira Patel", "Daughter", "08/06/2022", "Female", "5 Lakhs", ""),
    ("AM1005", "Arjun Patel", "Ira Patel", "Daughter", "08/06/2022", "Female", "5 Lakhs", ""),
    ("AM1006", "Sofia Lee", "Sofia Lee", "self", date(1998, 2, 27), "F", 300000, "New joiner"),
    ("AM1007", "Kabir Kapoor", "Kabir Kapoor", "SELF", "11.05.1987", "M", 300000, ""),
    ("AM1007", "Kabir Kapoor", "Anjali Kapoor", "Wife", "29.08.1989", "F", 300000, ""),
    ("AM1007", "Kabir Kapoor", "Rakesh Kapoor", "Father-in-law", "02.01.1958", "M", 300000, ""),
    ("AM1008", "Hannah Bose", "Hannah Bose", "Self", date(1992, 9, 9), "Female", 300000, ""),
    ("AM1008", "Hannah Bose", "Riya Bose", "Daughter", "15/03/2031", "Female", 300000, ""),
    ("AM1009", "Rohit Sharma", "Rohit Sharma", "SELF", "30/12/1986", "M", 500000, ""),
    ("AM1009", "Rohit Sharma", "Pooja Sharma", "Spouse", "12/12/1988", "F", 500000, ""),
    ("AM1009", "Rohit Sharma", "Kiara Sharma", "daughter", "01/07/2016", "F", 500000, ""),
    ("AM1010", "Ayesha Khan", "Ayesha Khan", "Self", "19/04/1996", "F", 300000, ""),
    ("AM1010", "Ayesha Khan", "Imran Khan", "Brother", "06/06/2001", "M", 300000, "Sibling cover?"),
    ("AM1011", "", "Manoj Verma", "Self", "23/09/1983", "M", 300000, ""),
]


def census_workbook():
    wb = Workbook()
    ws = wb.active
    ws.title = "Census"
    ws["A1"] = "Atlas Motors Pvt. Ltd. - Group Health Census (Renewal 2027)"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "Prepared by HR. Data as on 01/12/2026. Please check DOB before sending to insurer."
    ws["A2"].font = Font(italic=True, color="666666")
    headers = [
        "S.No",
        "Emp Code",
        "Employee Name",
        "Name of Member",
        "Relation",
        "D.O.B",
        "Sex",
        "Sum Insured (Rs)",
        "Remarks",
    ]
    ws.append([])
    ws.append(headers)
    for cell in ws[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5597")
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    serial = 0
    for row in CENSUS_ROWS:
        if row is None:
            ws.append([])
            continue
        serial += 1
        dob = row[4]
        if isinstance(dob, date):
            dob = datetime(dob.year, dob.month, dob.day)
        ws.append([serial, row[0], row[1], row[2], row[3], dob, row[5], row[6], row[7]])
        if isinstance(dob, datetime):
            ws.cell(row=ws.max_row, column=6).number_format = "DD-MM-YYYY"
    ws.append([])
    ws.append(["", "", "Total lives", serial])
    ws.cell(row=ws.max_row, column=3).font = Font(bold=True)
    for column, width in zip("ABCDEFGHI", (6, 11, 18, 18, 14, 13, 8, 16, 18)):
        ws.column_dimensions[column].width = width

    notes = wb.create_sheet("Notes")
    notes["A1"] = "Floater sum insured per family. Parents only with 50% co-pay."
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def census_preview_html():
    """The top of the census sheet drawn like excel, only for the sample card picture."""
    rows = [
        ["Atlas Motors Pvt. Ltd. - Group Health Census (Renewal 2027)"],
        ["Prepared by HR. Data as on 01/12/2026."],
        [],
        ["S.No", "Emp Code", "Employee Name", "Name of Member", "Relation", "D.O.B", "Sex", "Sum Insured"],
    ]
    for serial, row in enumerate([r for r in CENSUS_ROWS if r][:14], start=1):
        dob = row[4].strftime("%d-%m-%Y") if isinstance(row[4], date) else row[4]
        rows.append([serial, row[0], row[1], row[2], row[3], dob, row[5], row[6]])

    letters = "".join(f"<th>{c}</th>" for c in "ABCDEFGH")
    body = [f"<tr><th></th>{letters}</tr>"]
    for number, row in enumerate(rows, start=1):
        if number == 4:
            cells = "".join(f'<td class="head">{value}</td>' for value in row)
        elif len(row) == 1:
            cells = f'<td colspan="8"><b>{row[0]}</b></td>'
        else:
            cells = "".join(f"<td>{value}</td>" for value in row) or '<td colspan="8">&nbsp;</td>'
        body.append(f"<tr><th>{number}</th>{cells}</tr>")
    style = (
        "<style>td, th { font-size: 8pt; white-space: nowrap; } th { text-align: center; color: #555; }"
        " .head { background-color: #2f5597; color: #fff; font-weight: bold; }</style>"
    )
    return f"{style}<table>{''.join(body)}</table>"


def thumbnail(pdf_bytes, path, width=800):
    """First page as a jpg: the sample card picture, and the page shown on phones,
    where a pdf in an iframe does not render."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        page = doc[0]
        zoom = width / page.rect.width
        page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(path, jpg_quality=72)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gst = html_to_pdf(invoice_html(GST_INVOICE))
    scanned = scanned_pdf(html_to_pdf(invoice_html(SCANNED_INVOICE)))
    policy = html_to_pdf(POLICY_HTML)

    for name, data in (("gst-invoice", gst), ("scanned-invoice", scanned), ("health-policy", policy)):
        (OUT / f"{name}.pdf").write_bytes(data)
        thumbnail(data, OUT / f"{name}.jpg")
    (OUT / "member-census.xlsx").write_bytes(census_workbook())
    thumbnail(html_to_pdf(census_preview_html()), OUT / "member-census.jpg")
    print("samples written to", OUT)


if __name__ == "__main__":
    main()
