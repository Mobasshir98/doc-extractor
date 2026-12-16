"""Runs every sample through the live pipeline once and saves the result next to it.

The page shows these saved results first, so a visitor sees a real answer without
waiting or using up the free quota. Needs GEMINI_API_KEY (or OPENAI_API_KEY) in .env.

    .venv/Scripts/python scripts/save_results.py
"""

import json
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from extractor.pipeline import extract_document  # noqa: E402

SAMPLES = ROOT / "public" / "samples"

# same files and types as src/sections/extractor/samples.ts
RUNS = [
    ("gst-invoice", "gst-invoice.pdf", "auto"),
    ("scanned-invoice", "scanned-invoice.pdf", "auto"),
    ("health-policy", "health-policy.pdf", "auto"),
    ("member-census", "member-census.xlsx", "census"),
]


def main():
    load_dotenv(ROOT / ".env")
    only = sys.argv[1:]
    for sample_id, file_name, doc_type in RUNS:
        if only and sample_id not in only:
            continue
        result = extract_document((SAMPLES / file_name).read_bytes(), file_name, doc_type)
        result["saved_at"] = date.today().isoformat()
        out = SAMPLES / f"{sample_id}.json"
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        warnings = sum(1 for check in result["checks"] if check["level"] == "warning")
        print(f"{sample_id}: {result['document_type']} in {result['time_ms']} ms, {warnings} warnings")


if __name__ == "__main__":
    main()
