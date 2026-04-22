import os
import uuid
import tempfile
from typing import List, Tuple, Optional

from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyMuPDFLoader
from pinecone import Pinecone

from core.config import settings
from core.constants import CHUNK_SIZE, CHUNK_OVERLAP, RETRIEVER_TOP_K
from schemas.pdf import PdfUploadBulkResponse, PdfUploadResponse


# ── Embedding model ───────────────────────────────────────────────────────────
_embedding_model = OpenAIEmbeddings(
    model=settings.embedding_model,
    api_key=settings.openai_api_key,
    dimensions=settings.embedding_dimensions  # 1024 — matches Pinecone index
)

# ── Pinecone connection ───────────────────────────────────────────────────────
_pc = Pinecone(api_key=settings.pinecone_api_key)
_index = _pc.Index(settings.pinecone_index_name)

vectorstore = PineconeVectorStore(
    index=_index,
    embedding=_embedding_model,
)

# ── Shared retriever (same for all threads) ───────────────────────────────────
shared_retriever = vectorstore.as_retriever(
    search_kwargs={"k": RETRIEVER_TOP_K}
)

# ── Text splitter ─────────────────────────────────────────────────────────────
_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP
)


# ── Single PDF ingest ─────────────────────────────────────────────────────────
def ingest_pdf(file_bytes: bytes, filename: Optional[str] = None) -> PdfUploadResponse:
    sop_id = str(uuid.uuid4())
    safe_name = filename or "unknown.pdf"

    # mkstemp avoids Windows file locking issue with NamedTemporaryFile
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".pdf")
    try:
        # 1. Write bytes to temp file — fully closed before PyMuPDF reads it
        with os.fdopen(tmp_fd, 'wb') as tmp:
            tmp.write(file_bytes)

        # 2. Load pages
        loader = PyMuPDFLoader(tmp_path)
        pages = loader.load()

        # 3. Split into chunks
        chunks = _splitter.split_documents(pages)

        # 4. Tag every chunk with metadata
        for chunk in chunks:
            chunk.metadata['sop_id'] = sop_id
            chunk.metadata['file_name'] = safe_name

        # 5. Upsert to Pinecone
        vectorstore.add_documents(chunks)

    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return PdfUploadResponse(
        sop_id=sop_id,
        filename=safe_name,
        documents=len(pages),
        chunks=len(chunks),
        message="Ingested successfully"
    )


# ── Bulk ingest ───────────────────────────────────────────────────────────────
def ingest_many(files: List[Tuple[bytes, str]]) -> PdfUploadBulkResponse:
    results = []
    errors = []

    for file_bytes, filename in files:
        try:
            result = ingest_pdf(file_bytes, filename)
            results.append(result)
        except Exception as e:
            errors.append({"filename": filename, "reason": str(e)})
            continue  # one bad file never blocks the rest

    return PdfUploadBulkResponse(
        total=len(files),
        successful=len(results),
        failed=len(errors),
        results=results,
        errors=errors
    )
