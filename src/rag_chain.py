"""RAG chain for question answering with context."""
import google.generativeai as genai
from typing import List, Dict, Any
from config import settings
from src.embeddings import GeminiEmbeddings
from src.vector_store import SupabaseVectorStore


class RAGChain:
    """RAG pipeline combining retrieval and generation."""
    
    def __init__(self):
        """Initialize RAG chain with embeddings and vector store."""
        self.embeddings = GeminiEmbeddings()
        self.vector_store = SupabaseVectorStore()
        
        # Configure Gemini for generation
        genai.configure(api_key=settings.google_api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
    
    def retrieve_context(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Retrieve relevant context for a query.
        
        Args:
            query: User query
            top_k: Number of chunks to retrieve
            
        Returns:
            List of relevant document chunks
        """
        top_k = top_k or settings.top_k_results
        
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)
        
        # Search for similar chunks
        results = self.vector_store.similarity_search(
            query_embedding=query_embedding,
            top_k=top_k,
            similarity_threshold=0.3  # Lower threshold for better recall
        )
        
        return results
    
    def build_prompt(self, query: str, context_chunks: List[Dict[str, Any]]) -> str:
        """
        Build prompt with retrieved context.
        
        Args:
            query: User query
            context_chunks: Retrieved context chunks
            
        Returns:
            Formatted prompt string
        """
        from datetime import datetime
        current_time = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        if not context_chunks:
            # Fallback to general knowledge if no context found
            return f"""Bạn là trợ lý AI thông minh.
            
THỜI GIAN HIỆN TẠI: {current_time}

CÂU HỎI: {query}

HƯỚNG DẪN:
- Trả lời câu hỏi dựa trên kiến thức của bạn
- Trả lời bằng tiếng Việt một cách tự nhiên và hữu ích
- Nếu câu hỏi không rõ ràng, hãy yêu cầu làm rõ

TRẢ LỜI:"""
        
        # Format context (no source numbers in content)
        context_text = "\n\n".join([
            chunk['content']
            for chunk in context_chunks
        ])
        
        prompt = f"""Bạn là trợ lý AI thông minh, có khả năng trả lời câu hỏi dựa trên tài liệu được cung cấp HOẶC kiến thức chung của bạn.
THỜI GIAN HIỆN TẠI: {current_time}

NGỮ CẢNH TỪ TÀI LIỆU:
{context_text}

CÂU HỎI: {query}

HƯỚNG DẪN:
1. Đọc kỹ ngữ cảnh và câu hỏi.
2. Nếu ngữ cảnh có chứa thông tin để trả lời câu hỏi, hãy trả lời dựa trên ngữ cảnh đó.
3. Nếu ngữ cảnh KHÔNG liên quan hoặc KHÔNG đủ thông tin, hãy trả lời dựa trên kiến thức chung của bạn.
4. Luôn trả lời bằng tiếng Việt tự nhiên, hữu ích.
5. KHÔNG trích dẫn nguồn trong câu trả lời.

TRẢ LỜI:"""
        
        return prompt
    
    def generate_response(self, prompt: str) -> str:
        """
        Generate response using Gemini.
        
        Args:
            prompt: Formatted prompt with context
            
        Returns:
            Generated response
        """
        response = self.model.generate_content(prompt)
        return response.text
    
    def query(self, question: str, top_k: int = None) -> Dict[str, Any]:
        """
        End-to-end RAG query.
        
        Args:
            question: User question
            top_k: Number of context chunks to retrieve
            
        Returns:
            Dictionary with answer and source chunks
        """
        # Retrieve context
        context_chunks = self.retrieve_context(question, top_k)
        
        # Build prompt
        prompt = self.build_prompt(question, context_chunks)
        
        # Generate response
        answer = self.generate_response(prompt)
        
        return {
            'question': question,
            'answer': answer,
            'sources': context_chunks,
            'num_sources': len(context_chunks)
        }
