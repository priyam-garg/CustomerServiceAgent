"""Embedding generation using Google Gemini."""
import google.generativeai as genai
from typing import List
from backend.config import GEMINI_API_KEY


class EmbeddingGenerator:
    """Generate embeddings using Gemini API."""
    
    def __init__(self):
        self.model = "models/text-embedding-004"
        self._configure_api()
    
    def _configure_api(self):
        """Configure the Gemini API."""
        if GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
        else:
            print("Warning: GEMINI_API_KEY not set. Embeddings will not work.")
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        
        result = genai.embed_content(
            model=self.model,
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']
    
    def generate_query_embedding(self, query: str) -> List[float]:
        """Generate embedding for a search query."""
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        
        result = genai.embed_content(
            model=self.model,
            content=query,
            task_type="retrieval_query"
        )
        return result['embedding']
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        embeddings = []
        for text in texts:
            embedding = self.generate_embedding(text)
            embeddings.append(embedding)
        return embeddings


# Singleton instance
embedding_generator = EmbeddingGenerator()
