"""
Centralized OpenAI client manager to prevent connection issues
"""

import os
import openai
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class OpenAIClientManager:
    """Centralized manager for OpenAI client instances"""
    
    _instance = None
    _client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(OpenAIClientManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the OpenAI client with proper configuration"""
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment variables")
            
            # Create client with proper timeout and retry configuration
            self._client = openai.OpenAI(
                api_key=api_key,
                timeout=25.0,  # Reduced timeout for Railway free tier (30s limit)
                max_retries=4,  # Add retry logic
            )
            
            logger.info("OpenAI client initialized successfully with centralized manager")
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            raise
    
    @property
    def client(self):
        """Get the OpenAI client instance"""
        if self._client is None:
            self._initialize_client()
        return self._client
    
    def test_connection(self):
        """Test the OpenAI connection"""
        try:
            from .config import Config
            
            response = self._client.embeddings.create(
                model=Config.EMBEDDING_MODEL,  # Use consistent model from config
                input="Test connection"
            )
            return {
                "status": "SUCCESS",
                "tokens": response.usage.total_tokens,
                "dimensions": len(response.data[0].embedding),
                "model_used": Config.EMBEDDING_MODEL
            }
        except Exception as e:
            return {
                "status": "ERROR",
                "error": str(e),
                "error_type": type(e).__name__
            }

# Global instance - lazy initialization
_openai_manager = None

def get_openai_client():
    """Get the centralized OpenAI client"""
    global _openai_manager
    if _openai_manager is None:
        _openai_manager = OpenAIClientManager()
    return _openai_manager.client

def get_openai_manager():
    """Get the OpenAI manager instance"""
    global _openai_manager
    if _openai_manager is None:
        _openai_manager = OpenAIClientManager()
    return _openai_manager
