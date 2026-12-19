
# Development journal

## Unified document workspace

Replaced stacked setup and upload panels with a single native st.chat_input attachment composer. Streamlit handles file selection, attachment chips, removal, and submission. The sidebar owns assistant settings, masked API keys, document selection and deletion, help, and new-conversation controls. The frontend continues to call the existing RAGService.

Added workspace.py for validated ingestion and content fingerprints. Failed indexing attempts perform best-effort cleanup, preserve previous documents, and do not mark the file as indexed. Quick actions share the existing conversation pipeline. Existing citation snippets are escaped before HTML rendering.

Commands executed: pip install -r requirements.txt, pip install pytest fastapi httpx aiofiles, and python -B -m pytest -q -p no:cacheprovider --tb=short. The initial test collection needed aiofiles; the old test import used langchain.schema and now uses langchain_core.documents. AppTest required absolute script paths on the installed Streamlit version.

All 12 tests passed, with existing SDK and Pydantic deprecation warnings. Local Chrome verified one composer and its native upload control. No paid Gemini or Pinecone calls were made during tests. Public deployment verification is recorded separately after publishing.
Public verification: Chrome loaded the deployed Streamlit app frame and confirmed the Document workspace title, sidebar settings, three quick actions, format/size guidance, and exactly one chat composer. Local Chrome also selected and removed a real TXT attachment before submission. The 390-pixel mobile viewport had no horizontal overflow. Live Gemini/Pinecone answering was not exercised.

## Landing layout refinement

Before changes, Chrome measured 56 pixels of empty-home overflow at 1366 by 768. Reduced padding and hero spacing only for the empty landing state on sufficiently large viewports. Conversation scrolling remains native. Enlarged the existing wordmark and capped the native composer at 960 pixels with automatic margins.

The installed Streamlit version is 1.68.0. Its sidebar and page-configuration APIs do not expose desktop outside-click dismissal. Kept the native sidebar toggle and mobile behavior. No JavaScript or click-blocking overlays were added.
Verification: all 12 tests passed. Chrome measured zero landing overflow at 1440x900 and 1366x768, a 960px wide-screen composer, and no mobile horizontal overflow at 390x844. A seeded eight-message conversation retained one composer and omitted the landing hero. Existing SDK/Pydantic warnings remain.
Added the requested Hello there! greeting and a 170px stationary lavender onboarding cloud positioned outside the hero text in spare workspace space. A named container query hides it below 1300px of main-workspace width. Chrome confirmed desktop visibility, no extra scroll height, and mobile hiding. All 12 tests passed.
