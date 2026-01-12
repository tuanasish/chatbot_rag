"""Embedding generation using Google Gemini."""
import google.generativeai as genai
from typing import List, Union
from config import settings


class GeminiEmbeddings:
    """Generate embeddings using Google Gemini embedding model."""
    
    def __init__(self, api_key: str = None):
        """
        Initialize Gemini embeddings.
        
        Args:
            api_key: Google API key (defaults to settings)
        """
        self.api_key = api_key or settings.google_api_key
        genai.configure(api_key=self.api_key)
        self.model_name = 'models/text-embedding-004'
    
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        result = genai.embed_content(
            model=self.model_name,
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']
    
    def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding for a query.
        
        Args:
            query: Query text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        result = genai.embed_content(
            model=self.model_name,
            content=query,
            task_type="retrieval_query"
        )
        return result['embedding']
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        for text in texts:
            embedding = self.embed_text(text)
            embeddings.append(embedding)
        
        return embeddings
