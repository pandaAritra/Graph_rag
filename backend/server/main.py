import sys
import os
import shutil
from pathlib import Path
from contextlib import asynccontextmanager

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from graph.chunker import load_and_chunk
from graph.graph_builder import build_and_save_kg
from graph.graph_retriever import GraphRetriever

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"
GRAPH_FILE_PATH = str(BASE_DIR / "knowledge_graph.graphml")

DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.retriever = GraphRetriever(GRAPH_FILE_PATH)
    yield

app = FastAPI(title="Local GraphRAG with Grok", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class NaturalQueryRequest(BaseModel):
    query: str = Field(..., example="Who founded SpaceX and what does it manufacture?")
    k_hops: int = Field(default=2, ge=1, le=4)

# 1. Ingest Documents
@app.post("/documents")
async def upload_documents(request: Request, files: list[UploadFile] = File(...)):
    for file in files:
        destination = DOCUMENTS_DIR / os.path.basename(file.filename)
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        await file.close()

    chunks = load_and_chunk(str(DOCUMENTS_DIR))
    graph = build_and_save_kg(chunks, GRAPH_FILE_PATH)
    request.app.state.retriever = GraphRetriever(GRAPH_FILE_PATH)

    return {
        "status": "success",
        "saved_files": [f.filename for f in files],
        "chunks_created": len(chunks),
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges()
    }

# 2. Get Entire Graph
@app.get("/graph")
def get_graph(request: Request):
    return request.app.state.retriever.get_whole_graph()

# 3. POST /query (Natural Language GraphRAG via Grok)
@app.post("/query")
def chat_query(payload: NaturalQueryRequest, request: Request):
    retriever: GraphRetriever = request.app.state.retriever
    return retriever.query_graph_rag(query=payload.query, k_hops=payload.k_hops)