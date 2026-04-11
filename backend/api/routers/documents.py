"""
api/routers/documents.py

Document Ingestion API.
"""

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from core.logger import get_logger
from rag.document_processor import document_processor
from rag.vector_store import vector_store

logger = get_logger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Accepts PDF/DOCX/TXT files, extracts text, chunks it, embeds it, 
    and stores it in ChromaDB asynchronously.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename missing")

    logger.info(f"Receiving document upload: {file.filename}")
    
    try:
        content = await file.read()
        
        # CPU-heavy chunking
        chunks = document_processor.process_file(file.filename, content)
        if not chunks:
            return JSONResponse(status_code=422, content={"error": "Could not extract text from document."})
        
        # Async embedding and vector storage
        await vector_store.add_chunks(chunks)
        
        return {
            "status": "success",
            "filename": file.filename,
            "chunks_processed": len(chunks),
            "message": "Document successfully ingested and embedded."
        }
        
    except Exception as exc:
        logger.exception(f"Document ingestion failed for {file.filename}: {exc}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(exc)}")
