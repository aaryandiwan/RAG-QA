# RAG-QA
A document workspace for questions, summaries, and answers with source citations.

[Public app](https://rag-application26.streamlit.app) | [Local preview](http://localhost:8511)

## Use it

1. Open API settings in the sidebar and enter your Gemini and Pinecone keys.
2. Attach PDF, DOCX, TXT, or Markdown documents with **+** in the chat composer.
3. Remove unwanted attachments before sending. Submit to index the remaining files.
4. Ask a question or choose Summarize document, Extract key takeaways, or Explain simply.

The same composer handles uploads and follow-up questions. Files are limited to 20 MB each. The sidebar lists indexed documents and lets you choose which ones to search. Leave the selection empty to search the collection. New conversation clears chat while retaining documents.

## How it works

Documents are parsed, split into chunks, embedded with Gemini, and indexed in Pinecone. Retrieval supplies context to the answer model. Source excerpts are shown alongside answers.

Google Gemini handles cloud answers. Ollama is offered when it is detected on the app host. Ollama answers still depend on cloud embeddings and Pinecone indexing.

The interface shows progress while actual ingestion runs. Content fingerprints prevent the same file from being indexed again during reruns. Failed attempts can be retried. Credentials stay in the server session, with masked inputs. Configured keys are not automatically validated.

## Run locally

Requires Python 3.12. From the repository root:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.port 8511
~~~

Open http://localhost:8511. Enter keys in the sidebar. Existing environment configuration is supported through backend/.env. Never commit secrets.

## Deploy

Streamlit Community Cloud uses this repository, branch main, and entry point streamlit_app.py. Local and deployed versions use the same code. The native attachment composer requires Streamlit 1.49 or newer. The repository theme sets the upload limit and page colors.

A push updates a connected Community Cloud deployment. If the app has not refreshed, check its deployment logs or reboot it from the app dashboard. Deployment success must be checked on the public URL.

## Tests

~~~powershell
.\.venv\Scripts\python.exe -m pip install pytest fastapi httpx aiofiles
.\.venv\Scripts\python.exe -m pytest -q
~~~

Tests use mocked external services and a real TXT parser. They cover API routes, ingestion, file validation, duplicate prevention, retry, sidebar configuration, quick actions, and chat persistence.

## Limits

The app uploads selected files on submission. Full cloud indexing and answering require valid keys and available provider quota. Responses are generated after retrieval, without token streaming. Password controls mask keys but the server must process them. Sessions are temporary.

The existing backend uses the deprecated google.generativeai SDK and class-based Pydantic settings. These generate warnings and remain a future maintenance task.
