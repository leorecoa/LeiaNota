import io
import json
import zipfile


class UploadContentMismatchError(ValueError):
    """Raised when file content does not match the declared content type."""


def _decode_text(file_bytes: bytes) -> str:
    if b"\x00" in file_bytes:
        raise UploadContentMismatchError("binary content in text upload")
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UploadContentMismatchError("text upload is not valid UTF-8") from exc


def validate_upload_content(file_bytes: bytes, content_type: str) -> None:
    """Reject uploads whose bytes do not match the declared content type."""
    if content_type == "application/pdf":
        if not file_bytes.lstrip()[:5] == b"%PDF-":
            raise UploadContentMismatchError("content is not a PDF document")
        return

    if content_type == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        if not zipfile.is_zipfile(io.BytesIO(file_bytes)):
            raise UploadContentMismatchError("content is not a DOCX package")
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as package:
            names = set(package.namelist())
        if "word/document.xml" not in names:
            raise UploadContentMismatchError("DOCX package has no main document")
        return

    if content_type == "application/json":
        try:
            json.loads(_decode_text(file_bytes))
        except json.JSONDecodeError as exc:
            raise UploadContentMismatchError("content is not valid JSON") from exc
        return

    if content_type in {"text/html", "application/xhtml+xml"}:
        text = _decode_text(file_bytes).lstrip().lower()
        if not text.startswith("<"):
            raise UploadContentMismatchError("content is not HTML markup")
        return

    if content_type in {"text/plain", "text/markdown"}:
        _decode_text(file_bytes)
        return

    raise UploadContentMismatchError(f"unsupported content type: {content_type}")
