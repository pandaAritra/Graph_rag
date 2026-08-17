import spacy
import networkx as nx
from langchain_core.documents import Document

nlp = spacy.load("en_core_web_sm")

def extract_triples(doc_chunk: Document) -> list[dict]:
    doc = nlp(doc_chunk.page_content)
    triples = []

    for sent in doc.sents:
        subj, verb, obj = None, None, None
        for token in sent:
            if "subj" in token.dep_:
                subj = token.text
            elif token.pos_ == "VERB" and token.dep_ == "ROOT":
                verb = token.lemma_
            elif token.dep_ in ("dobj", "pobj", "attr"):
                obj = token.text

        if subj and verb and obj:
            triples.append({
                "source": subj.strip(),
                "target": obj.strip(),
                "relation": verb.strip(),
                "source_doc": doc_chunk.metadata.get("source_doc"),
                "chunk_id": doc_chunk.metadata.get("chunk_id"),
                "evidence": sent.text.strip()
            })
    return triples

def build_and_save_kg(chunks: list[Document], output_file: str) -> nx.DiGraph:
    G = nx.DiGraph()

    for chunk in chunks:
        triples = extract_triples(chunk)
        for t in triples:
            src, tgt = t["source"], t["target"]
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