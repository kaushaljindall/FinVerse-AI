"""
rag/document_processor.py

Extracts text from various document formats (PDF, DOCX, TXT) 
and splits them into manageable chunks for RAG.
"""

from __future__ import annotations

import io
from typing import List, Dict, Any

from PyPDF2 import PdfReader
from docx import Document

from core.logger import get_logger

logger = get_logger(__name__)

class DocumentProcessor:
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def process_file(self, filename: str, content: bytes) -> List[Dict[str, Any]]:
        """
        Detect file type and extract text, then chunk it.
        Returns a list of chunks with metadata.
        """
        ext = filename.split('.')[-1].lower() if '.' in filename else ""
        text = ""

        try:
            if ext == "pdf":
                reader = PdfReader(io.BytesIO(content))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
            elif ext in ["docx", "doc"]:
                doc = Document(io.BytesIO(content))
                text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
            else:
                # default to text/utf8
                text = content.decode("utf-8", errors="replace")
        except Exception as e:
            logger.error(f"Failed to extract document {filename}: {e}")
            return []

        return self.chunk_text(text, filename)

    def chunk_text(self, text: str, source: str) -> List[Dict[str, Any]]:
        """
        Basic sliding window text chunking.
        """
        words = text.split()
        chunks = []
        i = 0
        while i < len(words):
            chunk_words = words[i : i + self.chunk_size]
            chunk_text = " ".join(chunk_words)
            if chunk_text.strip():
                chunks.append({
                    "text": chunk_text,
                    "metadata": {"source": source}
                })
            i += self.chunk_size - self.overlap
        
        return chunks

# Singleton for reuse
document_processor = DocumentProcessor()
