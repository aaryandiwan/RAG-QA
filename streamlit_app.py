import os
import sys
import tempfile
import uuid
import streamlit as st

# Ensure backend directory and root directory are in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Page configuration
st.set_page_config(
    page_title="RAG-QA | Document Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

from pathlib import Path
st.html(Path(__file__).with_name("ui.css"))

# Load backend imports
try:
    from app.core.config import settings
    from app.services.rag_service import RAGService
    from app.services.ollama_service import check_ollama_status
    from app.utils.document_parser import parse_document
except Exception as e:
    st.error(f"Error loading RAG backend core: {e}")
    st.stop()

# Session State Initialization
if "messages" not in st.session_state:
    st.session_state.messages = []
if "indexed_docs" not in st.session_state:
    st.session_state.indexed_docs = {}
if "rag_service" not in st.session_state:
    st.session_state.rag_service = None

# Check Ollama Availability
ollama_online, installed_ollama_models = check_ollama_status()

st.html("""
<header class="workspace-header"><a class="wordmark" href="./">RAG<span>QA</span></a>
<span class="workspace-label">Your document workspace</span></header>
""")
if not st.session_state.messages:
    st.html("""
<section class="workspace-welcome">
<p class="eyebrow">A LITTLE LESS READING. A LITTLE MORE UNDERSTANDING.</p>
<h1>Your documents.<br><em>A clearer conversation.</em></h1>
<p class="intro">Bring your PDFs, notes, and reports. Ask a question, find the key points,<br class="desktop-break">
and follow every answer back to its source.</p>
</section>
""")
setup_panel = st.container(key="setup_panel")
upload_panel = st.container(key="upload_panel")

# ── Sidebar: Configuration ───────────────────────────────────────────
with st.sidebar:
    selected_ollama_model = "qwen2.5:3b"

    with setup_panel:
        if ollama_online:
            st.markdown("#### Choose your assistant")
            engine_choice = st.radio(
                "Select Model Provider",
                options=["Google Gemini (Cloud)", "Ollama Qwen (Local)"],
                index=0,
                help="Switch between cloud-based Gemini API or offline local open-source Ollama models.",
                label_visibility="collapsed"
            )

            if engine_choice == "Ollama Qwen (Local)":
                st.success("Connected to local Ollama (localhost:11434)")
                if installed_ollama_models:
                    selected_ollama_model = st.selectbox(
                        "Local Model",
                        options=installed_ollama_models,
                        index=0,
                        help="Detected models currently installed in your local Ollama library."
                    )
                st.caption("Answers run on the host machine. Document embeddings still use Gemini and Pinecone.")
            st.markdown("---")
        else:
            # When running on Cloud or without local daemon, cleanly default to Gemini without warnings
            engine_choice = "Google Gemini (Cloud)"
            st.markdown("#### Google Gemini")
            st.caption("Cloud assistant. No local installation needed.")
    with setup_panel, st.expander("API setup - add your keys here",
                                      expanded=not bool(st.session_state.get("user_gemini_key") and st.session_state.get("user_pinecone_key"))):
        st.caption("Add both keys once for this session, then upload your document below.")

        # Default to .env credentials if present
        default_gemini = st.session_state.get("user_gemini_key", "") or settings.GEMINI_API_KEY
        default_pinecone = st.session_state.get("user_pinecone_key", "") or settings.PINECONE_API_KEY

        gemini_key = st.text_input(
            "Google Gemini API Key",
            value=default_gemini,
            type="password",
            placeholder="AIzaSy...",
            help="Used for high-dimensional embeddings and cloud generation.",
        )

        pinecone_key = st.text_input(
            "Pinecone API Key",
            value=default_pinecone,
            type="password",
            placeholder="pcsk_...",
            help="Free Serverless vector database key from app.pinecone.io",
        )

        with st.expander("Advanced Vector Settings"):
            pinecone_index = st.text_input(
                "Index Name",
                value=st.session_state.get("user_pinecone_index", "rag-qa-index"),
                help="Target Pinecone vector index name"
            )
            pinecone_env = st.text_input(
                "Cloud Region",
                value=st.session_state.get("user_pinecone_env", "us-east-1"),
                help="Pinecone Serverless deployment region"
            )

        # Save credentials to session state
        st.session_state["user_gemini_key"] = gemini_key.strip()
        st.session_state["user_pinecone_key"] = pinecone_key.strip()
        st.session_state["user_pinecone_index"] = pinecone_index.strip()
        st.session_state["user_pinecone_env"] = pinecone_env.strip()

        keys_ready = bool(st.session_state["user_gemini_key"] and st.session_state["user_pinecone_key"])

        if not keys_ready:
            st.markdown("""
            <div style="font-size:0.8rem; color:#64748B; margin-top:8px; line-height:1.5;">
                Need free API keys?<br/>
                • <a href="https://aistudio.google.com/app/apikey" target="_blank" style="color:#2563EB; text-decoration:none;">Google AI Studio</a><br/>
                • <a href="https://app.pinecone.io/" target="_blank" style="color:#2563EB; text-decoration:none;">Pinecone Console</a>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.caption("Active · Session keys configured")

    st.markdown("---")
    with upload_panel:
        st.markdown("#### Start with a document")
        uploaded_file = st.file_uploader(
            "Upload a document",
            type=["pdf", "docx", "txt", "md"],
            help="Supported formats: PDF, DOCX, TXT, MD. Max 20MB.",
            disabled=not keys_ready,
        )

    def get_user_rag_service():
        """Get or initialize RAG service with the current session credentials."""
        if st.session_state.rag_service is None:
            st.session_state.rag_service = RAGService(
                gemini_api_key=st.session_state["user_gemini_key"],
                pinecone_api_key=st.session_state["user_pinecone_key"],
                pinecone_index=st.session_state.get("user_pinecone_index", "rag-qa-index"),
                pinecone_env=st.session_state.get("user_pinecone_env", "us-east-1"),
            )
        return st.session_state.rag_service

    if uploaded_file is not None and keys_ready:
        file_key = f"uploaded_{uploaded_file.name}_{uploaded_file.size}"
        if file_key not in st.session_state:
            with st.spinner(f"Ingesting '{uploaded_file.name}'..."):
                try:
                    ext = uploaded_file.name.split(".")[-1].lower()
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_path = tmp_file.name

                    try:
                        parsed_docs = parse_document(tmp_path, uploaded_file.name)
                        if not parsed_docs:
                            st.error("Document parsing failed: No extractable text detected.")
                        else:
                            service = get_user_rag_service()
                            doc_id = str(uuid.uuid4())

                            prog_bar = st.progress(0, text="Generating embeddings...")

                            def on_progress(current, total):
                                pct = min(int((current / total) * 100), 100)
                                prog_bar.progress(pct, text=f"Indexing: {current}/{total} chunks ({pct}%)...")

                            num_chunks = service.index_document(parsed_docs, doc_id, progress_callback=on_progress)
                            prog_bar.empty()

                            st.session_state.indexed_docs[doc_id] = {
                                "filename": uploaded_file.name,
                                "chunks": num_chunks,
                            }
                            st.session_state[file_key] = True
                            st.success(f"Indexed '{uploaded_file.name}' ({num_chunks} chunks)")
                    finally:
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)
                except Exception as err:
                    st.error(f"Ingestion error: {err}")

    # Active Documents List
    st.markdown("---")
    st.markdown(f"### Your documents ({len(st.session_state.indexed_docs)})")
    if st.session_state.indexed_docs:
        for doc_id, info in list(st.session_state.indexed_docs.items()):
            col1, col2 = st.columns([4, 1.2])
            with col1:
                st.caption(f"**{info['filename']}**  \n{info['chunks']} indexed chunks")
            with col2:
                if st.button("Delete", key=f"del_{doc_id}", help=f"Delete {info['filename']}"):
                    try:
                        service = get_user_rag_service()
                        service.delete_document(doc_id)
                        del st.session_state.indexed_docs[doc_id]
                        st.rerun()
                    except Exception as e:
                        st.error(f"Deletion failed: {e}")
    else:
        st.caption("No documents currently indexed.")

    if st.session_state.messages:
        if st.button("Clear Conversation", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

# ── Main Workspace ──────────────────────────────────────────────────
if not keys_ready:
    st.info("Open API setup above, add both keys, then upload a document to begin.")
elif not st.session_state.indexed_docs:
    st.caption("PDF, DOCX, TXT, or Markdown. Up to 20 MB per file.")
elif not st.session_state.messages:
    st.success("Your documents are ready. Ask a question below.")

if not st.session_state.messages:
    with st.container(key="question_ideas"):
        for col, title, prompt_text in zip(
            st.columns(3),
            ("Summarize", "Key takeaways", "Explain simply"),
            ("Summarize the main ideas in my documents.",
             "What are the key takeaways from my documents?",
             "Explain the main concepts in my documents in simpler terms."),
        ):
            if col.button(title, use_container_width=True,
                          disabled=not (keys_ready and st.session_state.indexed_docs)):
                st.session_state.starter_question = prompt_text
    st.caption("Answers draw on your documents. Open the sources to check the context.")

# Display Chat Messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander(f"Referenced Sources ({len(msg['sources'])})", expanded=False):
                for i, src in enumerate(msg["sources"], 1):
                    page_badge = f" · Page {src['page']}" if src.get("page") else ""
                    st.markdown(f"""
                    <div class="citation-card">
                        <span class="citation-badge">Source {i} — {src['filename']}{page_badge}</span>
                        <div style="font-size: 0.85rem; color: #475569; line-height: 1.45;">{src['content']}</div>
                    </div>
                    """, unsafe_allow_html=True)

# Chat Input Area
chat_placeholder = "Ask about your documents..." if keys_ready else "Add your API keys to start a conversation..."
chat_prompt = st.chat_input(chat_placeholder, disabled=not keys_ready)
if prompt := chat_prompt or st.session_state.pop("starter_question", None):
    if not st.session_state.indexed_docs:
        st.warning("Upload a document above before asking a question.")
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

                        doc_ids = list(st.session_state.indexed_docs.keys())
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
                                        <span class="citation-badge">Source {i} — {src['filename']}{page_badge}</span>
                                        <div style="font-size: 0.85rem; color: #475569; line-height: 1.45;">{src['content']}</div>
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
