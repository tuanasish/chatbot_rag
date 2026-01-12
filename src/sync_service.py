"""Document sync service for Google Drive."""
from typing import List, Dict, Any
from src.google_drive import GoogleDriveClient
from src.document_loader import DocumentLoader
from src.text_chunker import TextChunker
from src.embeddings import GeminiEmbeddings
from src.vector_store import SupabaseVectorStore
from config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SyncService:
    """Service for syncing documents from Google Drive to vector store."""
    
    def __init__(self):
        """Initialize sync service components."""
        self.drive_client = GoogleDriveClient()
        self.document_loader = DocumentLoader()
        self.text_chunker = TextChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap
        )
        self.embeddings = GeminiEmbeddings()
        self.vector_store = SupabaseVectorStore()
    
    def sync_folder(self, folder_id: str = None) -> Dict[str, Any]:
        """
        Sync all documents from Google Drive folder.
        
        Args:
            folder_id: Google Drive folder ID (defaults to settings)
            
        Returns:
            Sync statistics
        """
        folder_id = folder_id or settings.google_drive_folder_id
        
        logger.info(f"Starting sync from folder: {folder_id}")
        
        # Get supported files from Drive
        files = self.drive_client.get_supported_files(folder_id)
        logger.info(f"Found {len(files)} supported files")
        
        stats = {
            'total_files': len(files),
            'processed': 0,
            'skipped': 0,
            'errors': 0,
            'new_chunks': 0,
            'error_details': []
        }
        
        for file_info in files:
            try:
                # Check if file already exists in database
                existing = self.vector_store.get_document_by_drive_id(file_info['id'])
                
                if existing:
                    logger.info(f"Skipping existing file: {file_info['name']}")
                    stats['skipped'] += 1
                    continue
                
                # Process new file
                logger.info(f"Processing: {file_info['name']}")
                chunks_added = self._process_file(file_info)
                
                stats['processed'] += 1
                stats['new_chunks'] += chunks_added
                
            except Exception as e:
                error_msg = f"Error processing {file_info['name']}: {str(e)}"
                logger.error(error_msg)
                stats['errors'] += 1
                stats['error_details'].append(error_msg)
        
        logger.info(f"Sync complete: {stats}")
        return stats
    
    def _process_file(self, file_info: Dict[str, Any]) -> int:
        """
        Process a single file: download, chunk, embed, and store.
        
        Args:
            file_info: File metadata from Google Drive
            
        Returns:
            Number of chunks created
        """
        # Download file
        file_bytes = self.drive_client.download_file(file_info['id'])
        
        # Extract text
        file_type = file_info['extension']
        text = self.document_loader.load(
            file_bytes=file_bytes,
            file_type=file_type
        )
        
        logger.info(f"Extracted {len(text)} characters from {file_info['name']}")
        
        # Create document record
        document_id = self.vector_store.add_document(
            name=file_info['name'],
            source_type=file_type,
            drive_file_id=file_info['id'],
            file_size=int(file_info.get('size')) if file_info.get('size') else None
        )
        
        # Chunk text
        chunk_metadata = {
            'document_name': file_info['name'],
            'source_type': file_type
        }
        chunks = self.text_chunker.chunk_documents(text, metadata=chunk_metadata)
        
        logger.info(f"Created {len(chunks)} chunks")
        
        # Generate embeddings
        chunk_contents = [chunk['content'] for chunk in chunks]
        embeddings = self.embeddings.embed_batch(chunk_contents)
        
        # Add embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            chunk['embedding'] = embedding
        
        # Store chunks in vector database
        self.vector_store.add_chunks(document_id, chunks)
        
        logger.info(f"Stored {len(chunks)} chunks for document {document_id}")
        
        return len(chunks)
    
    def force_resync_file(self, drive_file_id: str):
        """
        Force resync a specific file (delete and re-process).
        
        Args:
            drive_file_id: Google Drive file ID
        """
        # Delete existing document
        existing = self.vector_store.get_document_by_drive_id(drive_file_id)
        if existing:
            self.vector_store.delete_document(existing['id'])
            logger.info(f"Deleted existing document: {existing['name']}")
        
        # Get file info and process
        folder_id = settings.google_drive_folder_id
        files = self.drive_client.list_files(folder_id)
        
        for file_info in files:
            if file_info['id'] == drive_file_id:
                self._process_file(file_info)
                logger.info(f"Resynced file: {file_info['name']}")
                return
        
        raise ValueError(f"File not found: {drive_file_id}")
