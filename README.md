# Graph RAG

## What Is It?
Graph RAG is an interactive Knowledge Graph Retrieval-Augmented Generation (RAG) application. Instead of relying on traditional vector-based semantic search, this project parses your plain text and PDF documents, extracts meaningful Subject-Verb-Object relationships (triples), and constructs a persistent, queryable Knowledge Graph.

When you ask the system a question, it locates a seed node in the graph, traverses the connected neighborhood (subgraph), and feeds those raw facts to a Large Language Model to synthesize a highly accurate, hallucination-free answer. 

You can extract facts using either a local NLP parser OR a powerful online LLM. It even features a built-in benchmarking suite to compare the accuracy and density of both extraction methods!

## Architecture / Dataflow

```mermaid
flowchart TD
    subgraph Frontend
        UI[Web UI / Vis-Network]
    end

    subgraph Backend FastAPI
        DOC_API[\"/documents (Upload)\"]
        QUERY_API[\"/query (Ask Question)\"]
        CHUNKER[chunker.py]
        BUILD_LOCAL[graph_builder.py<br>(SpaCy)]
        BUILD_ONLINE[graph_builder_online.py<br>(LLM Background Task)]
        RETRIEVER[graph_retriever.py]
        LLM[llm_manager.py]
    end

    subgraph Storage
        LOCAL_KG[(knowledge_graph.graphml)]
        ONLINE_KG[(knowledge_graph_online.graphml)]
    end

    %% Ingestion Flow
    UI -- "Upload Docs" --> DOC_API
    DOC_API --> CHUNKER
    CHUNKER -- "Chunks" --> BUILD_LOCAL
    CHUNKER -- "Chunks" --> BUILD_ONLINE
    BUILD_LOCAL -- "Save Local Graph" --> LOCAL_KG
    BUILD_ONLINE -- "Save Online Graph" --> ONLINE_KG

    %% Query Flow
    UI -- "Natural Language Query" --> QUERY_API
    QUERY_API --> RETRIEVER
    RETRIEVER -- "Fetch Seed Node & Subgraph" --> LOCAL_KG
    RETRIEVER -- "Fetch Seed Node & Subgraph" --> ONLINE_KG
    RETRIEVER -- "Subgraph Context + Query" --> LLM
    LLM -- "Generated Answer" --> QUERY_API
    QUERY_API -- "Response" --> UI
```

## What Does It Use?
The stack is built on modern dependencies:

**Backend**
* Python 3.14+
* FastAPI - Blazing fast REST API server
* NetworkX - In-memory graph data structure & traversal
* LangChain - Document loaders & semantic chunking
* SpaCy - Local, offline Natural Language Processing (en_core_web_sm)
* Google GenAI - Online LLM parsing & answering (Gemini 3.5 Flash)

**Frontend**
* HTML/CSS/JS - Pure vanilla frontend, no heavy frameworks
* Vis-Network.js - Interactive, physics-based graph rendering

## How To Start It

### Requirements
Before you begin, ensure you have your `.env` file or `start.py` configured with your desired API keys. The system includes an automatic fallback manager, so if you hit rate limits on Gemini, it will seamlessly fall back to Groq or OpenRouter:
```env
GEMINI_API_KEY="your-gemini-api-key-here"
GROQ_API_KEY="your-groq-api-key-here" (Optional)
OPENROUTER_API_KEY="your-openrouter-api-key-here" (Optional)
```

### Startup Instructions
1. Open your terminal or command prompt in the project root directory.
2. Synchronize and install all dependencies using the UV package manager:
   ```bash
   uv sync
   ```
3. Execute the cross-platform startup script:
   ```bash
   python start.py
   ```
The script will automatically boot the FastAPI backend server on port 8000 and launch the frontend user interface in your default web browser.

## How To Use It
Once the web interface is open:
* **Step 1:** Click "Choose Files" to upload `.txt`, `.md`, or `.pdf` files.
* **Step 2:** Click "Build / Rebuild Graph". The local SpaCy graph will render instantly, while the online LLM graph begins processing asynchronously in the background. The UI will actively poll the server and display a success message with the final node/edge counts when it finishes!
* **Step 3:** Use the "Graph Type Selector" dropdown to swap between viewing the local graph and the online graph once the background task completes. 
* **Step 4:** Ask the Chatbot a question! The system will dynamically trace the active graph and output a verifiable answer.
* **Step 5:** (Optional) Click "Run Benchmark" to evaluate the extraction quality against the internal ground truth data.
# Graph_rag
