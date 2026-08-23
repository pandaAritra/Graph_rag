import os
import uuid
from langchain_community.document_loaders import DirectoryLoader, TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

def load_and_chunk(folder_path: str, chunk_size: int = 500, chunk_overlap: int = 100) -> list[Document]:
    # Load txt and md files
    txt_loader = DirectoryLoader(
        folder_path,
        glob="**/*[.txt|.md]",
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

    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    from langchain_experimental.text_splitter import SemanticChunker

    try:
        # The correct model name string for Gemini embeddings
        embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
        splitter = SemanticChunker(embeddings)
        chunks = splitter.split_documents(raw_docs)
        print("Semantic chunking successful using models/text-embedding-004")
    except Exception as e:
        print(f"Semantic chunking failed ({e}), falling back to recursive...")
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        fallback_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )
        chunks = fallback_splitter.split_documents(raw_docs)

    for idx, chunk in enumerate(chunks):
        source = os.path.basename(chunk.metadata.get("source", "unknown"))
        chunk.metadata["chunk_id"] = f"{source}_chunk_{idx}_{uuid.uuid4().hex[:6]}"
        chunk.metadata["source_doc"] = source

    return chunks