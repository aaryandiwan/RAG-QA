"""Document ingestion used by the unified composer."""

from hashlib import sha256
from pathlib import Path
import tempfile
import uuid

from app.utils.document_parser import parse_document


def ingest_document(upload, service, documents: dict, fingerprints: dict) -> str:
    data = upload.getvalue()
    extension = Path(upload.name).suffix.lower()
    if extension not in {".pdf", ".docx", ".txt", ".md"}:
        raise ValueError("Choose a PDF, DOCX, TXT, or Markdown file.")
    if not data or len(data) > 20 * 1024 * 1024:
        raise ValueError("Choose a non-empty file of up to 20 MB.")
    fingerprint = sha256(extension.encode() + data).hexdigest()
    if fingerprint in fingerprints:
        return fingerprints[fingerprint]
    with tempfile.NamedTemporaryFile(suffix=extension, delete=False) as handle:
        handle.write(data)
        path = Path(handle.name)
    try:
        parsed = parse_document(str(path), upload.name)
        if not parsed:
            raise ValueError("No readable text was found in this document.")
        doc_id = str(uuid.uuid4())
        try:
            count = service.index_document(parsed, doc_id)
        except Exception:
            try:
                service.delete_document(doc_id)
            except Exception:
                pass
            raise
        documents[doc_id] = {"filename": upload.name, "chunks": count}
        fingerprints[fingerprint] = doc_id
        return doc_id
    finally:
        path.unlink(missing_ok=True)
