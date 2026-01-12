"""Text chunking utilities for RAG."""
from typing import List


class TextChunker:
    """Splits text into overlapping chunks for better context retrieval."""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Maximum size of each chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to split
            
        Returns:
            List of text chunks
        """
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            # Calculate end position
            end = start + self.chunk_size
            
            # If this is not the last chunk, try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings near the end position
                sentence_ends = ['. ', '! ', '? ', '.\n', '!\n', '?\n']
                best_break = end
                
                # Search backwards from end position for sentence boundary
                search_start = max(start, end - 200)  # Don't search too far back
                for i in range(end, search_start, -1):
                    for sep in sentence_ends:
                        if text[i:i+len(sep)] == sep:
                            best_break = i + len(sep)
                            break
                    if best_break != end:
                        break
                
                end = best_break
            
            # Extract chunk
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - self.chunk_overlap
            
            # Ensure we make progress
            if chunks and start <= end - self.chunk_overlap:
                start = end
        
        return chunks
    
    def chunk_documents(self, text: str, metadata: dict = None) -> List[dict]:
        """
        Split text into chunks with metadata.
        
        Args:
            text: Text to split
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of dictionaries with 'content', 'chunk_index', and 'metadata'
        """
        chunks = self.split_text(text)
        
        result = []
        for idx, chunk in enumerate(chunks):
            chunk_data = {
                'content': chunk,
                'chunk_index': idx,
                'metadata': metadata or {}
            }
            result.append(chunk_data)
        
        return result
