# Graph RAG

An interactive Knowledge Graph Retrieval-Augmented Generation (RAG) app. Upload `.txt`, `.md`, or `.pdf` documents to build knowledge graphs using both local NLP (spaCy) and online LLMs (Gemini with Groq/OpenRouter fallback), explore them in an interactive graph viewer, and ask grounded natural-language questions.

## Setup

1. Install dependencies using [uv](https://docs.astral.sh/uv/) (Python 3.14+):
   ```bash
   uv sync
   ```

2. Create a `.env` file in the project root (see `.env.example`):
   ```env
   GEMINI_API_KEY="your-gemini-api-key"
   GROQ_API_KEY=""        # optional fallback
   OPENROUTER_API_KEY=""  # optional fallback
   ```

## Run

```bash
python start.py
```

This starts the FastAPI backend at `http://localhost:8000` and serves the frontend at `http://localhost:3000`.

## Features

- **Dual Graph Extraction:** Instant local spaCy SVO extraction + background LLM extraction.
- **Interactive Visualization:** Switch between Local and Online graphs with Vis-Network.
- **GraphRAG Q&A:** Retrieves k-hop subgraphs around query entities to ground LLM answers.
- **Benchmarking:** Compares local vs. online extraction accuracy and graph density against `backend/ground_truth.json`.
