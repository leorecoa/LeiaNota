import io
import zipfile

import pytest

from app.services.upload_validation import (
    UploadContentMismatchError,
    validate_upload_content,
)

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _docx_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        package.writestr("[Content_Types].xml", "<Types/>")
        package.writestr("word/document.xml", "<w:document/>")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("content", "content_type"),
    [
        (b"%PDF-1.7\nconteudo", "application/pdf"),
        (_docx_bytes(), DOCX),
        (b'{"nota": 1}', "application/json"),
        (b"<html><body>nota</body></html>", "text/html"),
        ("texto simples".encode(), "text/plain"),
        (b"# titulo", "text/markdown"),
    ],
)
def test_matching_content_is_accepted(content, content_type):
    validate_upload_content(content, content_type)


@pytest.mark.parametrize(
    ("content", "content_type"),
    [
        (b"texto disfarcado", "application/pdf"),
        (b"PK\x03\x04 nao e pacote", DOCX),
        (b"nao e json", "application/json"),
        (b"texto sem marcacao", "text/html"),
        (b"\x89PNG\r\n\x1a\n\x00binario", "text/plain"),
        (b"\xff\xfe\x00\x01", "text/markdown"),
    ],
)
def test_disguised_content_is_rejected(content, content_type):
    with pytest.raises(UploadContentMismatchError):
        validate_upload_content(content, content_type)


def test_zip_without_main_document_is_not_docx():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        package.writestr("outro.txt", "conteudo")
    with pytest.raises(UploadContentMismatchError):
        validate_upload_content(buffer.getvalue(), DOCX)
