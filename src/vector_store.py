"""Supabase vector store operations."""
from typing import List, Dict, Any, Optional
from supabase import create_client, Client
from config import settings


class SupabaseVectorStore:
    """Vector store using Supabase with pgvector."""
    
    def __init__(self, url: str = None, key: str = None):
        """
        Initialize Supabase vector store.
        
        Args:
            url: Supabase project URL
            key: Supabase API key
        """
        self.url = url or settings.supabase_url
        self.key = key or settings.supabase_key
        self.client: Client = create_client(self.url, self.key)
    
    def add_document(self, name: str, source_type: str, 
                    drive_file_id: str, file_size: int = None) -> int:
        """
        Add document metadata to database.
        
        Args:
            name: Document name
            source_type: File type (pdf, docx, xlsx)
            drive_file_id: Google Drive file ID
            file_size: File size in bytes
            
        Returns:
            Document ID
        """
        result = self.client.table('documents').insert({
            'name': name,
            'source_type': source_type,
            'drive_file_id': drive_file_id,
            'file_size': file_size
        }).execute()
        
        return result.data[0]['id']
    
    def add_chunks(self, document_id: int, chunks: List[Dict[str, Any]]):
        """
        Add document chunks with embeddings.
        
        Args:
            document_id: Document ID from documents table
            chunks: List of chunk dictionaries with content, embedding, chunk_index
        """
        chunk_records = []
        for chunk in chunks:
            chunk_records.append({
                'document_id': document_id,
                'content': chunk['content'],
                'embedding': chunk['embedding'],
                'chunk_index': chunk['chunk_index'],
                'metadata': chunk.get('metadata', {})
            })
        
        # Insert in batches to avoid request size limits
        batch_size = 100
        for i in range(0, len(chunk_records), batch_size):
            batch = chunk_records[i:i + batch_size]
            self.client.table('document_chunks').insert(batch).execute()
    
    def similarity_search(self, query_embedding: List[float], 
                         top_k: int = 5,
                         similarity_threshold: float = 0.5) -> List[Dict[str, Any]]:
        """
        Search for similar document chunks.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score (0-1)
            
        Returns:
            List of matching chunks with metadata
        """
        result = self.client.rpc(
            'match_documents',
            {
                'query_embedding': query_embedding,
                'match_count': top_k,
                'similarity_threshold': similarity_threshold
            }
        ).execute()
        
        return result.data
    
    def delete_document(self, document_id: int):
        """
        Delete document and all its chunks.
        
        Args:
            document_id: Document ID to delete
        """
        self.client.table('documents').delete().eq('id', document_id).execute()
    
    def get_document_by_drive_id(self, drive_file_id: str) -> Optional[Dict[str, Any]]:
        """
        Get document by Google Drive file ID.
        
        Args:
            drive_file_id: Google Drive file ID
            
        Returns:
            Document data or None if not found
        """
        result = self.client.table('documents')\
            .select('*')\
            .eq('drive_file_id', drive_file_id)\
            .execute()
        
        if result.data:
            return result.data[0]
        return None
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """
        List all documents in the database.
        
        Returns:
            List of document metadata
        """
        result = self.client.table('documents')\
            .select('*')\
            .order('created_at', desc=True)\
            .execute()
        
        return result.data
