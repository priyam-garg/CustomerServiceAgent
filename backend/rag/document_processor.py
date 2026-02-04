"""Document processor for extracting text from various file formats."""
import os
from pathlib import Path
from typing import List, Dict, Any
import PyPDF2
from docx import Document as DocxDocument
from backend.config import UPLOADS_DIR, CHUNK_SIZE, CHUNK_OVERLAP


class DocumentProcessor:
    """Process uploaded documents and split into chunks."""
    
    def __init__(self):
        self.supported_extensions = {'.pdf', '.txt', '.docx', '.doc'}
    
    def is_supported(self, filename: str) -> bool:
        """Check if file type is supported."""
        ext = Path(filename).suffix.lower()
        return ext in self.supported_extensions
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from a document."""
        ext = Path(file_path).suffix.lower()
        
        if ext == '.pdf':
            return self._extract_pdf(file_path)
        elif ext == '.txt':
            return self._extract_txt(file_path)
        elif ext in ['.docx', '.doc']:
            return self._extract_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    def _extract_pdf(self, file_path: str) -> str:
        """Extract text from PDF file."""
        text = ""
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    
    def _extract_txt(self, file_path: str) -> str:
        """Extract text from TXT file."""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            return file.read().strip()
    
    def _extract_docx(self, file_path: str) -> str:
        """Extract text from DOCX file."""
        doc = DocxDocument(file_path)
        text = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text.append(paragraph.text)
        return "\n".join(text)
    
    def chunk_text(self, text: str, chunk_size: int = CHUNK_SIZE, 
                   overlap: int = CHUNK_OVERLAP) -> List[str]:
        """Split text into overlapping chunks."""
        if not text:
            return []
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            
            # Try to find a good break point (paragraph or sentence)
            if end < text_length:
                # Look for paragraph break
                break_point = text.rfind('\n\n', start, end)
                if break_point == -1:
                    # Look for sentence break
                    break_point = text.rfind('. ', start, end)
                if break_point == -1:
                    # Look for any newline
                    break_point = text.rfind('\n', start, end)
                if break_point > start:
                    end = break_point + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap if end < text_length else text_length
        
        return chunks
    
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """Process a document and return chunks with metadata."""
        text = self.extract_text(file_path)
        chunks = self.chunk_text(text)
        
        filename = Path(file_path).name
        return {
            'filename': filename,
            'total_chars': len(text),
            'chunk_count': len(chunks),
            'chunks': chunks
        }


# Singleton instance
document_processor = DocumentProcessor()
