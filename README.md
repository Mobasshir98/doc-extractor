# doc-extractor

Upload an invoice, an insurance policy, a scan or a messy Excel member list and get clean, structured data back, with checks that flag what doesn't add up.

- **Live demo:** https://mobasshir-doc-extractor.vercel.app (pick a sample or upload your own)
- Every sample document in `public/samples` is made up. The scanned invoice has one wrong line on purpose.

![Scanned invoice read and checked](docs/demo.jpg)

- **extractor/**: Python. PyMuPDF reads PDFs, openpyxl reads Excel, Gemini fills Pydantic schemas through structured outputs, plain Python checks the result. The model is called with the OpenAI SDK, so the same code runs on OpenAI by setting `OPENAI_API_KEY` instead.
- **api/**: Flask, three routes: `/api/extract`, `/api/export` (Excel download) and `/api/health`.
- **src/**: Next.js 16, React 19, TypeScript, MUI, React Query.

## How it works

1. **Read the file.** Digital PDFs are read from their text layer. If a page has no real text (a scan or a photo), the pages are sent to the model as images instead. Excel and CSV files are read sheet by sheet.
2. **AI fills a fixed schema.** The model has to answer in one fixed shape, with `null` for anything the document doesn't say. It is told to copy numbers as printed and never fix them, so mistakes in the document reach the checks.
3. **Code checks the result.** Nothing here is left to the model:
   - Invoices: quantity × rate on every line, line total vs subtotal, tax rate × taxable value, subtotal + tax vs total, GSTIN format and checksum, CGST + SGST for same-state and IGST for inter-state supply, due date after invoice date.
   - Policies: period length, start before end, net premium + tax vs total, members with a date of birth or age, duplicate members.
   - Member lists: every row is checked for missing or impossible dates of birth, unknown relationships and genders, duplicates, families with no employee row and different sums insured in one family.

For spreadsheets the model never sees the whole file. It gets the first 15 rows and says which row has the headers, which column is which and whether dates are day-first. Every row is then read and cleaned in code, so a 5,000 row file costs the same as a 15 row one and no row can be skipped or made up by the model.

## Run it locally

Needs Python 3.12+ and Node 20+.

```bash
python -m venv .venv
.venv/Scripts/activate        # source .venv/bin/activate on mac / linux
pip install -r requirements-dev.txt
npm install

cp .env.example .env          # add a GEMINI_API_KEY (free from aistudio.google.com/apikey)
npm run dev                   # web on http://localhost:3000, api on 5328
```

Without a key the page still works with the saved sample results, live runs return a "switched off" message.

Tests: `npm test` (pytest, no network calls, the model is stubbed).

Scripts:

- `python scripts/make_samples.py` rebuilds the sample PDFs, the Excel file and their pictures.
- `python scripts/save_results.py` runs every sample through the model once and saves the result next to it, so the page can show it without a live call.

## Limits

- Files up to 4 MB, PDFs up to 10 pages, 3 scanned pages per run, sheets up to 5,000 rows.
- 10 live runs per visitor per hour and 300 per day overall (`HOURLY_LIMIT`, `DAILY_LIMIT`). Kept in memory, so it is per server instance. Good enough for a demo, use Redis or similar for anything real.
- The app doesn't store files, but on Gemini's free tier Google may keep and review what is sent to the model, so the page asks for sample documents only. For real documents use a paid Gemini or OpenAI key, neither trains on API data.
- When the free quota runs out, live runs return a "try again later" message and the saved sample results keep working.

## Deploy

One Vercel project. Next.js serves the page and `api/index.py` runs as a Python function. In dev, Next rewrites `/api/*` to Flask on port 5328.

Env: `GEMINI_API_KEY` (or `OPENAI_API_KEY`), optional `LLM_MODEL` (default `gemini-3.5-flash-lite`, or `gpt-5.4-mini` with an OpenAI key), `HOURLY_LIMIT`, `DAILY_LIMIT`.
