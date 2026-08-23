import networkx as nx
from langchain_core.documents import Document
from google import genai
from pydantic import BaseModel
import json
import time

class Triple(BaseModel):
    subject: str
    relation: str
    object: str
    evidence: str
    source_doc: str

class TriplesList(BaseModel):
    triples: list[Triple]

def build_and_save_kg_online(chunks: list[Document], output_file: str) -> nx.DiGraph:
    G = nx.DiGraph()
    client = genai.Client()

    if not chunks:
        nx.write_graphml(G, output_file)
        return G

    from .llm_manager import LLMManager
    llm = LLMManager()

    # Combine all chunks into one giant text
    combined_text = ""
    for c in chunks:
        source = c.metadata.get("source_doc", "unknown")
        combined_text += f"\n--- Source Document: {source} ---\n{c.page_content}\n"

    prompt = f"Extract all meaningful subject-relation-object triples from the following text. The text contains multiple sections from different source documents. For each triple, provide the exact sentence as evidence and specify the 'source_doc' it came from based on the headers.\n\nText:\n{combined_text}"
    
    result = []
    print(f"Sending 1 giant batch request for {len(chunks)} chunks using Fallback LLM Manager...")
    
    try:
        data = llm.generate_json(prompt, TriplesList)
        for t in data.get("triples", []):
            result.append({
                "source": t["subject"].strip(),
                "target": t["object"].strip(),
                "relation": t["relation"].strip(),
                "source_doc": t.get("source_doc", "unknown").strip(),
                "chunk_id": "batch",
                "evidence": t.get("evidence", "").strip()
            })
        print("Batch extraction successful!")
    except Exception as e:
        print(f"Failed to extract triples: {e}")

    for t in result:
        src, tgt = t["source"], t["target"]
        if not src or not tgt: continue
        G.add_node(src, label="Entity", id=src)
        G.add_node(tgt, label="Entity", id=tgt)
        G.add_edge(
            src,
            tgt,
            relation=t["relation"],
            source_doc=t["source_doc"],
            chunk_id=t["chunk_id"],
            evidence=t["evidence"]
        )

    nx.write_graphml(G, output_file)
    return G
