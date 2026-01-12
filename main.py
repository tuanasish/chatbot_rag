"""FastAPI application for RAG chatbot."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging

from src.rag_chain import RAGChain
from src.sync_service import SyncService
from src.vector_store import SupabaseVectorStore
from config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="RAG Chatbot API",
    description="Chatbot với RAG sử dụng Google Drive, Gemini, và Supabase",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
rag_chain = RAGChain()
sync_service = SyncService()
vector_store = SupabaseVectorStore()


# Pydantic models for request/response
class ChatRequest(BaseModel):
    """Chat request model."""
    question: str
    top_k: Optional[int] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    question: str
    answer: str
    sources: List[Dict[str, Any]]
    num_sources: int


class SyncResponse(BaseModel):
    """Sync response model."""
    total_files: int
    processed: int
    skipped: int
    errors: int
    new_chunks: int
    error_details: List[str] = []


class DocumentResponse(BaseModel):
    """Document metadata response."""
    id: int
    name: str
    source_type: str
    drive_file_id: str
    created_at: str


# OpenAI-compatible models for Open WebUI integration
class OpenAIMessage(BaseModel):
    """OpenAI message format."""
    role: str
    content: str


class OpenAIChatRequest(BaseModel):
    """OpenAI chat completion request."""
    model: str = "rag-chatbot"
    messages: List[OpenAIMessage]
    stream: Optional[bool] = False
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None


class OpenAIChoice(BaseModel):
    """OpenAI choice format."""
    index: int
    message: OpenAIMessage
    finish_reason: str = "stop"


class OpenAIUsage(BaseModel):
    """OpenAI usage format."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class OpenAIChatResponse(BaseModel):
    """OpenAI chat completion response."""
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[OpenAIChoice]
    usage: OpenAIUsage


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "RAG Chatbot API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat endpoint with RAG.
    
    Args:
        request: Chat request with question
        
    Returns:
        Chat response with answer and sources
    """
    try:
        logger.info(f"Chat request: {request.question}")
        result = rag_chain.query(request.question, top_k=request.top_k)
        return ChatResponse(**result)
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sync", response_model=SyncResponse)
async def sync_documents():
    """
    Sync documents from Google Drive.
    
    Returns:
        Sync statistics
    """
    try:
        logger.info("Starting document sync")
        stats = sync_service.sync_folder()
        return SyncResponse(**stats)
    except Exception as e:
        logger.error(f"Sync error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents", response_model=List[DocumentResponse])
async def list_documents():
    """
    List all documents in the database.
    
    Returns:
        List of document metadata
    """
    try:
        documents = vector_store.list_documents()
        return [DocumentResponse(**doc) for doc in documents]
    except Exception as e:
        logger.error(f"List documents error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{document_id}")
async def delete_document(document_id: int):
    """
    Delete a document and all its chunks.
    
    Args:
        document_id: Document ID to delete
        
    Returns:
        Success message
    """
    try:
        vector_store.delete_document(document_id)
        return {"message": f"Document {document_id} deleted successfully"}
    except Exception as e:
        logger.error(f"Delete document error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# ============ OpenAI-compatible endpoints for Open WebUI ============

@app.get("/v1/models")
async def list_models():
    """List available models (OpenAI-compatible)."""
    import time
    return {
        "object": "list",
        "data": [
            {
                "id": "rag-chatbot",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "local",
                "permission": [],
                "root": "rag-chatbot",
                "parent": None,
            }
        ]
    }


@app.post("/v1/chat/completions", response_model=OpenAIChatResponse)
async def openai_chat_completions(request: OpenAIChatRequest):
    """
    OpenAI-compatible chat completions endpoint.
    This allows Open WebUI to connect to the RAG chatbot.
    """
    import time
    import uuid
    
    try:
        # Extract the last user message as the question
        user_messages = [m for m in request.messages if m.role == "user"]
        if not user_messages:
            raise HTTPException(status_code=400, detail="No user message provided")
        
        question = user_messages[-1].content
        logger.info(f"OpenAI-compatible chat request: {question}")
        
        # Use RAG chain to get answer
        result = rag_chain.query(question, top_k=5)
        answer = result['answer']
        
        # Add source citation - only show the first/most relevant source
        if result.get('sources') and len(result['sources']) > 0:
            first_source = result['sources'][0]
            doc_name = first_source.get('metadata', {}).get('document_name', 'Unknown')
            if doc_name != 'Unknown':
                sources_text = f"\n\n---\n**Nguồn tham khảo:** {doc_name}"
                answer += sources_text
        
        # Create OpenAI-compatible response
        response = OpenAIChatResponse(
            id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
            created=int(time.time()),
            model=request.model,
            choices=[
                OpenAIChoice(
                    index=0,
                    message=OpenAIMessage(role="assistant", content=answer),
                    finish_reason="stop"
                )
            ],
            usage=OpenAIUsage(
                prompt_tokens=len(question.split()),
                completion_tokens=len(answer.split()),
                total_tokens=len(question.split()) + len(answer.split())
            )
        )
        
        return response
        
    except Exception as e:
        logger.error(f"OpenAI chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
