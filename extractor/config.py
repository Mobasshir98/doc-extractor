import os

from extractor.log import log_warning


def _int_env(name, default):
    """An env number read at import. A typo falls back to the default instead of stopping the app."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        log_warning(f"{name} is not a number, using {default}", {"value": raw})
        return default


# gemini has an openai compatible endpoint, so the same openai client talks to either one.
# a GEMINI_API_KEY wins over an OPENAI_API_KEY (gemini has a free tier)
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
# flash-lite read all four samples right in 3 to 8 s. 3.8 flash got the same invoice right
# but took about 35 s a call on the free tier
DEFAULT_MODELS = {"gemini": "gemini-3.5-flash-lite", "openai": "gpt-5.4-mini"}
# empty means the default model of whichever provider has a key
LLM_MODEL = os.environ.get("LLM_MODEL", "").strip()
LLM_TIMEOUT_S = _int_env("LLM_TIMEOUT_S", 60)
MAX_RETRIES = 2

# vercel refuses request bodies over 4.5 MB, so the app stops a little below that
MAX_FILE_BYTES = 4 * 1024 * 1024

# a pdf page with less text than this has no usable text layer (a scan or a photo)
SCANNED_PAGE_CHARS = 50
MAX_PDF_PAGES = 10
MAX_TEXT_CHARS = 60_000
# scans go to the model as page images, which cost far more than text
MAX_VISION_PAGES = 3
VISION_WIDTH = 1400

MAX_SHEET_ROWS = 5000
MAX_SHEET_COLUMNS = 40
# rows of each sheet the model sees to map the columns, the rest never reach it
MAPPING_PREVIEW_ROWS = 15

# live runs per visitor per hour, and per server instance per day (0 turns the limit off)
HOURLY_LIMIT = _int_env("HOURLY_LIMIT", 10)
DAILY_LIMIT = _int_env("DAILY_LIMIT", 300)
