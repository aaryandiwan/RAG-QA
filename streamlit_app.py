import os
import sys
from pathlib import Path
from html import escape

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import settings
from app.services.rag_service import RAGService
from app.services.ollama_service import check_ollama_status
from workspace import ingest_document

st.set_page_config(page_title="RAG-QA | Document workspace", layout="wide", initial_sidebar_state="auto")
st.html(ROOT / "ui.css")
for name, value in {"messages": [], "indexed_docs": {}, "rag_service": None, "uploaded_hashes": {}}.items():
    if name not in st.session_state:
        st.session_state[name] = value

ollama_online, installed_models = check_ollama_status()
selected_ollama_model = "qwen2.5:3b"


def get_user_rag_service():
    configuration = (st.session_state.user_gemini_key, st.session_state.user_pinecone_key,
                     st.session_state.user_pinecone_index, st.session_state.user_pinecone_env)
    if st.session_state.rag_service is None:
        st.session_state.rag_service = RAGService(
            gemini_api_key=configuration[0], pinecone_api_key=configuration[1],
            pinecone_index=configuration[2], pinecone_env=configuration[3])
    return st.session_state.rag_service


with st.sidebar:
    st.markdown("### RAG-QA")
    st.caption("Your document workspace")
    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.markdown("#### Assistant")
    options = ["Google Gemini (Cloud)"] + (["Ollama Qwen (Local)"] if ollama_online else [])
    engine_choice = st.selectbox("Answer with", options, label_visibility="collapsed")
    if engine_choice == "Ollama Qwen (Local)":
        if installed_models:
            selected_ollama_model = st.selectbox("Local model", installed_models)
        st.caption("Runs on the host. Embeddings still use Gemini and Pinecone.")
    else:
        st.caption("Cloud answers. No local model installation needed.")
    with st.expander("API settings"):
        st.text_input("Google Gemini API key", type="password", key="user_gemini_key",
                      value=st.session_state.get("user_gemini_key", settings.GEMINI_API_KEY))
        st.text_input("Pinecone API key", type="password", key="user_pinecone_key",
                      value=st.session_state.get("user_pinecone_key", settings.PINECONE_API_KEY))
        st.caption("Keys are held in this server session. Never share them in a question.")
    with st.expander("Advanced settings"):
        st.text_input("Index name", key="user_pinecone_index", value=st.session_state.get("user_pinecone_index", "rag-qa-index"))
        st.text_input("Cloud region", key="user_pinecone_env", value=st.session_state.get("user_pinecone_env", "us-east-1"))
    keys_ready = bool(st.session_state.user_gemini_key.strip() and st.session_state.user_pinecone_key.strip())
    st.caption("Gemini configured" if st.session_state.user_gemini_key.strip() else "Gemini key needed")
    st.caption("Pinecone configured" if st.session_state.user_pinecone_key.strip() else "Pinecone key needed")
    st.markdown(f"#### Your documents · {len(st.session_state.indexed_docs)}")
    for doc_id, info in list(st.session_state.indexed_docs.items()):
        label, action = st.columns([4, 1])
        label.caption(info["filename"])
        if action.button("×", key=f"delete_{doc_id}", help=f"Remove {info['filename']}"):
            try:
                get_user_rag_service().delete_document(doc_id)
                del st.session_state.indexed_docs[doc_id]
                st.session_state.uploaded_hashes = {k: v for k, v in st.session_state.uploaded_hashes.items() if v != doc_id}
                st.rerun()
            except Exception:
                st.error("Could not remove this document. Try again.")
    st.session_state.document_scope = [doc for doc in st.session_state.get("document_scope", []) if doc in st.session_state.indexed_docs]
    selected_docs = st.multiselect("Search documents", list(st.session_state.indexed_docs),
        format_func=lambda doc: st.session_state.indexed_docs[doc]["filename"],
        help="Leave empty to search all indexed documents.", key="document_scope")
    with st.expander("Help"):
        st.markdown("[Get a Gemini key](https://aistudio.google.com/app/apikey) · [Pinecone console](https://app.pinecone.io/)")
        st.caption("PDF, DOCX, TXT, MD · Up to 20 MB per file. Add keys in API settings, then attach documents with +.")

st.html('<header class="workspace-header"><span class="wordmark">RAG<span>QA</span></span></header>')
if not st.session_state.messages:
    st.html("""
<section class="workspace-welcome">
<p class="eyebrow">A SPACE TO THINK WITH YOUR DOCUMENTS</p>
<h1>Your documents.<br><em>A clearer conversation.</em></h1>
<p class="intro hero-greeting">Hello there! नमस्ते!</p>
<aside class="onboarding-cloud" aria-label="Before you begin">
<strong>Before you begin</strong>
<span>Add Gemini &amp; Pinecone keys in the sidebar.</span>
</aside>
</section>
""")
    with st.container(key="question_ideas"):
        for column, title, question in zip(st.columns(3),
            ("Summarize document", "Extract key takeaways", "Explain simply"),
            ("Summarize my documents.", "Extract the key takeaways from my documents.",
             "Explain the main concepts in my documents simply.")):
            if column.button(title, use_container_width=True):
                if not st.session_state.indexed_docs:
                    st.info("Attach a document with + in the composer first.")
                elif not keys_ready:
                    st.info("Add your keys in the sidebar API settings.")
                else:
                    st.session_state.starter_question = question

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander(f"Sources ({len(message['sources'])})"):
                for source in message["sources"]:
                    st.caption(f"{source['filename']} | Page {source.get('page') or 'not reported'}")
                    st.text(source["content"])

st.caption("Attach with + · PDF, DOCX, TXT, MD · 20 MB per file")
submission = st.chat_input("Ask anything about your documents...", key="composer",
    accept_file="multiple", file_type=["pdf", "docx", "txt", "md"], max_upload_size=20)
prompt = st.session_state.pop("starter_question", None)
if submission:
    prompt = submission.text.strip()
    if not keys_ready:
        st.warning("Add your Gemini and Pinecone keys in the sidebar API settings, then resend.")
        prompt = None
    else:
        failed = False
        for upload in submission.files:
            try:
                with st.status(f"Preparing {upload.name}", expanded=True) as status:
                    st.write("Extracting text and indexing the document.")
                    service = get_user_rag_service()
                    result = ingest_document(upload, service, st.session_state.indexed_docs,
                                             st.session_state.uploaded_hashes)
                    status.update(label=f"{upload.name} · Ready to chat", state="complete", expanded=False)
            except Exception as error:
                st.error(f"Could not prepare {upload.name}: {error}")
                failed = True
        if failed:
            prompt = None
        if submission.files and not prompt and not failed:
            st.rerun()
if prompt:
    if not st.session_state.indexed_docs:
        st.warning("Attach a document with + before asking a question.")
    else:
        # Check if Ollama was selected but is offline
        is_ollama_mode = (engine_choice == "Ollama Qwen (Local)")
        if is_ollama_mode and not ollama_online:
            st.error("Cannot query via Ollama: Local Ollama server is not running on localhost:11434. Please start Ollama or switch to Google Gemini (Cloud) in the assistant selector.")
        else:
            # Append User Message
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # Assistant Thinking & Retrieval
            with st.chat_message("assistant"):
                spinner_label = "Reasoning via local Ollama Qwen..." if is_ollama_mode else "Searching vectors and synthesizing via Gemini..."
                with st.spinner(spinner_label):
                    try:
                        service = get_user_rag_service()

                        # Convert conversation history
                        history = []
                        for i in range(0, len(st.session_state.messages) - 1, 2):
                            if i + 1 < len(st.session_state.messages):
                                history.append({
                                    "human": st.session_state.messages[i]["content"],
                                    "ai": st.session_state.messages[i+1]["content"]
                                })

                        doc_ids = selected_docs or list(st.session_state.indexed_docs.keys())
                        result = service.query(
                            question=prompt,
                            document_ids=doc_ids,
                            conversation_history=history,
                            top_k=8,
                            engine="ollama" if is_ollama_mode else "gemini",
                            ollama_model=selected_ollama_model,
                        )

                        st.markdown(result.answer)

                        sources_data = [
                            {
                                "filename": s.filename,
                                "page": s.page,
                                "content": s.content
                            }
                            for s in result.sources
                        ]

                        if sources_data:
                            with st.expander(f"Referenced Sources ({len(sources_data)})", expanded=False):
                                for i, src in enumerate(sources_data, 1):
                                    page_badge = f" · Page {src['page']}" if src.get("page") else ""
                                    st.markdown(f"""
                                    <div class="citation-card">
                                        <span class="citation-badge">Source {i} — {escape(src['filename'])}{page_badge}</span>
                                        <div style="font-size: 0.85rem; color: #475569; line-height: 1.45;">{escape(src['content'])}</div>
                                    </div>
                                    """, unsafe_allow_html=True)

                        # Save to session history
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": result.answer,
                            "sources": sources_data
                        })

                    except Exception as e:
                        clean_error = str(e)
                        if "Connection refused" in clean_error or "11434" in clean_error:
                            clean_error = "Ollama connection lost. Please ensure 'ollama' is running in the background."
                        elif "429" in clean_error:
                            clean_error = "Gemini rate limit exceeded. Please wait a moment or switch to 'Ollama Qwen (Local)' in the assistant selector for local answers."

                        st.error(f"Error: {clean_error}")
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": f"An error occurred: {clean_error}",
                            "sources": []
                        })
