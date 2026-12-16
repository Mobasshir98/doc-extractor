import io
import sys
from pathlib import Path

# vercel runs this file from api/, the extractor package sits one level up
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, request, send_file  # noqa: E402
from werkzeug.exceptions import RequestEntityTooLarge  # noqa: E402

from extractor import config, llm  # noqa: E402
from extractor.export import to_xlsx  # noqa: E402
from extractor.files import UserError, detect_kind  # noqa: E402
from extractor.limits import RateLimiter  # noqa: E402
from extractor.log import log_error  # noqa: E402
from extractor.pipeline import extract_document  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_FILE_BYTES + 64 * 1024
limiter = RateLimiter()


def _error(message, status):
    return jsonify({"message": message}), status


def _client_key():
    forwarded = request.headers.get("x-forwarded-for", "")
    return request.headers.get("x-real-ip") or forwarded.split(",")[0].strip() or request.remote_addr or "unknown"


@app.errorhandler(RequestEntityTooLarge)
def too_large(_):
    return _error("The file is larger than 4 MB.", 413)


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "model": llm.model_name()})


@app.post("/api/extract")
def extract():
    upload = request.files.get("file")
    if upload is None:
        return _error("Choose a file to extract.", 400)
    data = upload.read()
    if len(data) > config.MAX_FILE_BYTES:
        return _error("The file is larger than 4 MB.", 413)
    # a wrong file type is turned away before it uses up one of the visitor's runs
    if detect_kind(data, upload.filename or "") is None:
        return _error("Upload a PDF, a photo or scan (PNG, JPG, WebP), or an Excel or CSV file.", 400)
    if not limiter.allow(_client_key()):
        return _error("That's the limit of live runs for now. The samples still show saved results.", 429)
    try:
        result = extract_document(data, upload.filename or "", request.form.get("type", "auto"))
    except UserError as error:
        return _error(error.message, error.status)
    except llm.LlmNotConfigured:
        return _error("Live extraction is switched off on this server. The samples still show saved results.", 503)
    except llm.LlmBusy:
        return _error("The AI model's free quota is used up for now. Try again later, the samples still show saved results.", 429)
    except llm.LlmFailed:
        return _error("The AI model did not give a usable answer. Please try again.", 502)
    except Exception as error:
        log_error("extract failed", error, {"file": upload.filename})
        return _error("Something went wrong while reading this file.", 500)
    return jsonify(result)


@app.post("/api/export")
def export():
    result = request.get_json(silent=True)
    if not isinstance(result, dict):
        return _error("Nothing to export.", 400)
    try:
        content = to_xlsx(result)
    except (KeyError, TypeError, AttributeError):
        return _error("This result can't be exported.", 400)
    name = {"invoice": "invoice", "insurance_policy": "policy", "census": "census"}.get(
        result.get("document_type"), "extraction"
    )
    return send_file(
        io.BytesIO(content),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"{name}.xlsx",
    )
