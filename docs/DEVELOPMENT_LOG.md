
# Development journal

## Unified document workspace

Replaced stacked setup and upload panels with a single native st.chat_input attachment composer. Streamlit handles file selection, attachment chips, removal, and submission. The sidebar owns assistant settings, masked API keys, document selection and deletion, help, and new-conversation controls. The frontend continues to call the existing RAGService.

Added workspace.py for validated ingestion and content fingerprints. Failed indexing attempts perform best-effort cleanup, preserve previous documents, and do not mark the file as indexed. Quick actions share the existing conversation pipeline. Existing citation snippets are escaped before HTML rendering.

Commands executed: pip install -r requirements.txt, pip install pytest fastapi httpx aiofiles, and python -B -m pytest -q -p no:cacheprovider --tb=short. The initial test collection needed aiofiles; the old test import used langchain.schema and now uses langchain_core.documents. AppTest required absolute script paths on the installed Streamlit version.

All 12 tests passed, with existing SDK and Pydantic deprecation warnings. Local Chrome verified one composer and its native upload control. No paid Gemini or Pinecone calls were made during tests. Public deployment verification is recorded separately after publishing.
Public verification: Chrome loaded the deployed Streamlit app frame and confirmed the Document workspace title, sidebar settings, three quick actions, format/size guidance, and exactly one chat composer. Local Chrome also selected and removed a real TXT attachment before submission. The 390-pixel mobile viewport had no horizontal overflow. Live Gemini/Pinecone answering was not exercised.
