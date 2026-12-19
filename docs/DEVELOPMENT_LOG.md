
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

## Empty-home viewport overflow fix

Chrome isolated redundant empty-home bottom padding (80px on mobile and 96px below the former 640px desktop-height breakpoint), on top of Streamlit's separately reserved 132px composer area. Scoped the 16px bottom padding to every empty homepage and removed the height gate from the existing desktop compact rule. No backend, composer, cloud, typography or conversation layout changes.

Browser verification: zero vertical/horizontal overflow at 1800x950, 1366x768, 1280x720, 390x844 and 390x740. The 390x740 page previously overflowed by 59px. Short viewports retain necessary scrolling (1366x600, 390x667 and 360x640). Desktop 1366x639 overflow decreased from 182px to 25px. The cloud remains visible at 1800px and hidden on narrower workspaces; exactly one composer remains. A temporary browser-only 1800px content block confirmed native scrolling still works (scrollTop 500, overflow-y auto). Existing tests: 12 passed, with pre-existing SDK/Pydantic deprecation warnings.

## Streamlit toolbar visibility

Set client.toolbarMode to minimal, following https://docs.streamlit.io/develop/concepts/architecture/app-chrome. Minimal mode can retain externally supplied Community Cloud actions, so ui.css hides only stToolbarActions, stAppDeployButton and stMainMenu via semantic data-testid selectors. The header and stToolbar remain intact because they contain the sidebar toggle. No margins or padding changed, so no new top gap is introduced.

Local Chrome verified hidden toolbar actions, a working sidebar expand button, all three quick actions, and exactly one composer. All 12 tests passed with the two existing deprecation warnings. Community Cloud controls outside the application iframe cannot be reliably hidden by application CSS or configuration; this change does not claim to remove host-managed controls in that outer page. CSS test identifiers may require review after future Streamlit upgrades.
