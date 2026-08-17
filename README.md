// ...existing code...
# Local GraphRAG Explorer

An interactive Knowledge Graph RAG (Retrieval-Augmented Generation) application. The system extracts subject-verb-object relationships from raw text files using NLP, builds a persistent property graph, and performs multi-hop subgraph context retrieval to answer natural language questions via the Gemini API.
uv sync
## Project Structure

```text
graph_rag/
├── backend/
│   ├── data/documents/          # Upload-ready text files
│   ├── graph/
│   │   ├── chunker.py           # LangChain text loader and chunker
│   │   ├── graph_builder.py     # NLP triple extraction and GraphML builder
│   │   └── graph_retriever.py   # Subgraph search and Gemini integration
│   └── server/
│       └── main.py              # FastAPI backend endpoints
├── frontend/
│   └── index.html               # Vis-Network web interface
├── .env                         # Environment variables (API keys)
├── pyproject.toml               # Dependency definitions (managed by uv)
├── start.ps1                    # One-click startup script (Windows PowerShell)
├── start.py                     # One-click startup script (Cross-platform Python)
├── README.md


Getting Started

Open a terminal in the project root and sync dependencies with uv:
uv sync


Start the backend server and frontend using the startup script:
python start.py


The start.py script launches the server and frontend so the app can be opened in the browser once startup completes.

Upload-ready text files are kept in the data/documents folder. You can place your .txt documents there before importing or indexing content in the application.

Notes
Make sure your .env file contains the required API keys and configuration values before running the app.
If you are using the backend folder structure directly, the upload folder is typically under documents, which is the same document storage location referenced above.
