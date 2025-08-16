import openai
from typing import List, Dict
import logging
from .config import Config
from .cache import cache_embeddings
from .openai_client import get_openai_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Embedder:
    def __init__(self):
        if not Config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required. Please set it in your .env file.")
        
        # Use centralized OpenAI client instead of creating new instance
        self.client = get_openai_client()
    
    @cache_embeddings
    def embed_text(self, texts: List[str]) -> List[Dict]:
        """
        Generate embeddings with Railway-optimized batching strategy
        """
        try:
            # Strategy 2.1: Break large texts into smaller chunks for Railway free tier
            max_chunk_size = 800  # Reduced from typical 1000+ chars
            batched_texts = []
            
            for text in texts:
                if len(text) > max_chunk_size:
                    # Split into smaller chunks
                    chunks = [text[i:i+max_chunk_size] for i in range(0, len(text), max_chunk_size)]
                    batched_texts.extend(chunks)
                    logger.info(f"Split text of {len(text)} chars into {len(chunks)} chunks")
                else:
                    batched_texts.append(text)
            
            # Process in smaller batches for Railway
            batch_size = 3  # Reduced from typical 5-10
            all_results = []
            
            logger.info(f"Processing {len(batched_texts)} text chunks in batches of {batch_size}")
            
            for i in range(0, len(batched_texts), batch_size):
                batch = batched_texts[i:i+batch_size]
                batch_num = (i // batch_size) + 1
                total_batches = (len(batched_texts) + batch_size - 1) // batch_size
                
                logger.info(f"Processing batch {batch_num}/{total_batches} with {len(batch)} texts")
                
                try:
                    # Individual batch timeout of 15s (well under Railway's 30s limit)
                    response = self.client.embeddings.create(
                        input=batch,
                        model=Config.EMBEDDING_MODEL,
                        timeout=15.0  # Reduced timeout for Railway
                    )
                    
                    # Track token usage
                    total_tokens = response.usage.total_tokens
                    logger.info(f"Batch {batch_num} completed: {total_tokens} tokens used")
                    
                    # Process batch results
                    for j, embedding_data in enumerate(response.data):
                        original_index = i + j
                        all_results.append({
                            'embedding': embedding_data.embedding,
                            'text': batch[j],
                            'index': original_index,
                            'token_usage': total_tokens
                        })
                        
                except Exception as batch_error:
                    logger.error(f"Batch {batch_num} failed: {batch_error}")
                    # Continue with other batches instead of failing completely
                    raise Exception(f"Batch {batch_num} failed: {str(batch_error)}")
            
            logger.info(f"All {len(batched_texts)} chunks processed successfully")
            return all_results
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            # Add specific timeout handling
            if "timeout" in str(e).lower() or "timed out" in str(e).lower():
                logger.warning("Embedding request timed out, this may cause issues on Railway free tier")
            raise Exception(f"Failed to generate embeddings: {str(e)}")
    
    def embed_single_text(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        result = self.embed_text([text])
        return result[0]['embedding']

# Global embedder instance
embedder = Embedder()

def embed_text(texts: List[str]) -> List[Dict]:
    """Convenience function to embed texts"""
    return embedder.embed_text(texts)