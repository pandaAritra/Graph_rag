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
from graph.graph_builder_online import build_and_save_kg_online
from graph.graph_retriever import GraphRetriever
from benchmark import run_benchmark_metrics

from fastapi import FastAPI, File, Request, UploadFile, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"
GRAPH_FILE_PATH = str(BASE_DIR / "knowledge_graph.graphml")
GRAPH_FILE_PATH_ONLINE = str(BASE_DIR / "knowledge_graph_online.graphml")

DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.retriever = GraphRetriever(GRAPH_FILE_PATH)
    app.state.retriever_online = GraphRetriever(GRAPH_FILE_PATH_ONLINE)
    app.state.online_build_status = "idle"
    
    try:
        yield  # Application runs while yielded
    finally:
        # Cleanup on server shutdown
        print("Shutting down... cleaning up graph files and uploaded documents.")
        for file_path in [GRAPH_FILE_PATH, GRAPH_FILE_PATH_ONLINE]:
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Failed to delete {file_path}: {e}")
                    
        if DOCUMENTS_DIR.exists():
            for doc_file in DOCUMENTS_DIR.iterdir():
                if doc_file.is_file():
                    try:
                        doc_file.unlink()
                    except Exception as e:
                        print(f"Failed to delete {doc_file}: {e}")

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
    graph_type: str = Field(default="local")

def background_build_online(chunks):
    app.state.online_build_status = "building"
    try:
        print("Starting background online graph build...")
        build_and_save_kg_online(chunks, GRAPH_FILE_PATH_ONLINE)
        app.state.retriever_online = GraphRetriever(GRAPH_FILE_PATH_ONLINE)
        app.state.online_build_status = "complete"
        print("Background online graph build complete.")
    except Exception as e:
        print(f"Background build failed: {e}")
        app.state.online_build_status = "error"

# 1. Ingest Documents
@app.post("/documents")
async def upload_documents(request: Request, background_tasks: BackgroundTasks, files: list[UploadFile] = File(...)):
    for file in files:
        destination = DOCUMENTS_DIR / os.path.basename(file.filename)
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        await file.close()

    chunks = load_and_chunk(str(DOCUMENTS_DIR))
    
    # Build Local NLP Graph synchronously (fast)
    graph = build_and_save_kg(chunks, GRAPH_FILE_PATH)
    request.app.state.retriever = GraphRetriever(GRAPH_FILE_PATH)
    
    # Build Online LLM Graph in Background to prevent timeout
    background_tasks.add_task(background_build_online, chunks)

    return {
        "status": "success",
        "saved_files": [f.filename for f in files],
        "chunks_created": len(chunks),
        "local_nodes": graph.number_of_nodes(),
        "local_edges": graph.number_of_edges(),
        "online_nodes": "Building in background...",
        "online_edges": "Building in background..."
    }

# 2. Get Entire Graph
@app.get("/graph")
def get_graph(request: Request, graph_type: str = "local"):
    if graph_type == "online":
        return request.app.state.retriever_online.get_whole_graph()
    return request.app.state.retriever.get_whole_graph()

# 3. POST /query (Natural Language GraphRAG via Grok)
@app.post("/query")
def chat_query(payload: NaturalQueryRequest, request: Request):
    if payload.graph_type == "online":
        retriever: GraphRetriever = request.app.state.retriever_online
    else:
        retriever: GraphRetriever = request.app.state.retriever
    return retriever.query_graph_rag(query=payload.query, k_hops=payload.k_hops)

# 4. GET /benchmark
@app.get("/benchmark")
def get_benchmark():
    return run_benchmark_metrics()

# 5. GET /status
@app.get("/status")
def get_status(request: Request):
    nodes = 0
    edges = 0
    if request.app.state.online_build_status == "complete":
        if hasattr(request.app.state, "retriever_online") and request.app.state.retriever_online.G:
            nodes = request.app.state.retriever_online.G.number_of_nodes()
            edges = request.app.state.retriever_online.G.number_of_edges()
    return {
        "online_build_status": getattr(request.app.state, "online_build_status", "idle"),
        "nodes": nodes,
        "edges": edges
    }