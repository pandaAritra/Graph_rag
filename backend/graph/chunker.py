import os
import uuid
from langchain_community.document_loaders import DirectoryLoader, TextLoader, PyPDFLoader
from langchain_experimental.text_splitter import SemanticChunker
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document

def load_and_chunk(folder_path: str) -> list[Document]:
    # Load txt and md files
    txt_loader = DirectoryLoader(
        folder_path,
        glob="**/*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"}
    )
    # Load pdf files
    pdf_loader = DirectoryLoader(
        folder_path,
        glob="**/*.pdf",
        loader_cls=PyPDFLoader
    )
    
    raw_docs = txt_loader.load() + pdf_loader.load()

    # Initialize embeddings model for SemanticChunker
    # Assumes GEMINI_API_KEY is available in environment
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    
    # Initialize SemanticChunker
    splitter = SemanticChunker(embeddings)
    
    chunks = splitter.split_documents(raw_docs)

    for idx, chunk in enumerate(chunks):
        source = os.path.basename(chunk.metadata.get("source", "unknown"))
        chunk.metadata["chunk_id"] = f"{source}_chunk_{idx}_{uuid.uuid4().hex[:6]}"
        chunk.metadata["source_doc"] = source

    return chunks