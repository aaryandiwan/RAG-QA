from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from streamlit.testing.v1 import AppTest
from workspace import ingest_document


def upload(name="notes.txt", data=b"Photosynthesis converts light into chemical energy."):
    return SimpleNamespace(name=name, getvalue=lambda: data)


def test_text_ingestion_deduplicates_and_allows_reupload_after_removal():
    service = Mock()
    service.index_document.return_value = 2
    documents, fingerprints = {}, {}
    doc = ingest_document(upload(), service, documents, fingerprints)
    assert documents[doc]["filename"] == "notes.txt"
    assert service.index_document.call_count == 1
    assert ingest_document(upload(), service, documents, fingerprints) == doc
    assert service.index_document.call_count == 1
    fingerprints.clear()
    documents.clear()
    assert ingest_document(upload(), service, documents, fingerprints) != doc


@pytest.mark.parametrize("name,data", [("bad.exe", b"data"), ("empty.txt", b""), ("huge.txt", b"x" * (20*1024*1024+1))])
def test_invalid_uploads_never_index(name, data):
    service = Mock()
    with pytest.raises(ValueError):
        ingest_document(upload(name, data), service, {}, {})
    service.index_document.assert_not_called()


def test_failed_ingestion_can_retry_without_losing_previous_documents():
    service = Mock()
    service.index_document.side_effect = [RuntimeError("index failed"), 1]
    documents, fingerprints = {"old": {"filename": "old.txt"}}, {}
    with pytest.raises(RuntimeError):
        ingest_document(upload(), service, documents, fingerprints)
    assert set(documents) == {"old"} and not fingerprints
    ingest_document(upload(), service, documents, fingerprints)
    assert len(documents) == 2


def test_sidebar_and_single_composer():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"), default_timeout=40).run()
    assert not app.exception
    assert len(app.chat_input) == 1
    assert len(app.sidebar.text_input) == 4
    assert not app.file_uploader
    assert len(app.button) >= 4
    next(b for b in app.button if b.label == "Summarize document").click().run()
    assert any("Attach a document" in i.value for i in app.info)


def test_action_uses_selected_document_and_preserves_thread():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"), default_timeout=40).run()
    inputs={i.label:i for i in app.text_input}
    inputs["Google Gemini API key"].set_value("test")
    inputs["Pinecone API key"].set_value("test")
    app.run()
    service = Mock()
    service.query.return_value = SimpleNamespace(answer="A grounded summary.", sources=[])
    app.session_state.rag_service = service
    app.session_state.indexed_docs = {"doc": {"filename": "notes.txt", "chunks": 1}}
    app.run()
    next(b for b in app.button if b.label == "Summarize document").click().run()
    assert not app.exception
    service.query.assert_called_once()
    assert service.query.call_args.kwargs["document_ids"] == ["doc"]
    assert len(app.session_state.messages) == 2
    app.run()
    assert service.query.call_count == 1
    next(b for b in app.button if b.label == "New conversation").click().run()
    assert not app.session_state.messages
    assert app.session_state.indexed_docs
