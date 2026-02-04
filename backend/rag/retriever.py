"""Vector store and retrieval using ChromaDB."""
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from backend.rag.embeddings import embedding_generator
from backend.config import CHROMA_PERSIST_DIR, TOP_K_RESULTS


class Retriever:
    """Vector store and semantic search using ChromaDB."""
    
    def __init__(self):
        self.client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self.collection_name = "support_docs"
        self._init_collection()
    
    def _init_collection(self):
        """Initialize or get the collection."""
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_document(self, doc_id: str, chunks: List[str], 
                     metadata: Optional[Dict[str, Any]] = None) -> int:
        """Add document chunks to the vector store."""
        if not chunks:
            return 0
        
        # Generate embeddings
        embeddings = embedding_generator.generate_embeddings_batch(chunks)
        
        # Prepare IDs and metadata
        ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = []
        for i, chunk in enumerate(chunks):
            meta = {
                "doc_id": doc_id,
                "chunk_index": i,
                "chunk_length": len(chunk)
            }
            if metadata:
                meta.update(metadata)
            metadatas.append(meta)
        
        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        
        return len(chunks)
    
    def search(self, query: str, top_k: int = TOP_K_RESULTS) -> List[Dict[str, Any]]:
        """Search for relevant documents."""
        # Generate query embedding
        query_embedding = embedding_generator.generate_query_embedding(query)
        
        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        formatted_results = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                formatted_results.append({
                    'content': doc,
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else 0,
                    'relevance_score': 1 - (results['distances'][0][i] if results['distances'] else 0)
                })
        
        return formatted_results
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete all chunks for a document."""
        try:
            # Get all chunk IDs for this document
            results = self.collection.get(
                where={"doc_id": doc_id},
                include=[]
            )
            
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                return True
            return False
        except Exception as e:
            print(f"Error deleting document: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get collection statistics."""
        return {
            "total_chunks": self.collection.count(),
            "collection_name": self.collection_name
        }
    
    def clear_all(self):
        """Clear all documents from the collection."""
        self.client.delete_collection(self.collection_name)
        self._init_collection()


# Singleton instance
retriever = Retriever()
