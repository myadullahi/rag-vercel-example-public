import os
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

load_dotenv()

class Config:
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    
    # Milvus Configuration
    MILVUS_HOST = os.getenv("MILVUS_HOST", "")
    MILVUS_TOKEN = os.getenv("MILVUS_TOKEN", "")
    MILVUS_COLLECTION_NAME = os.getenv("MILVUS_COLLECTION_NAME", "ad_copy_gen_v1")
    COLLECTION_NAME = MILVUS_COLLECTION_NAME  # Alias for backward compatibility
    
    # Application Configuration
    MAX_HISTORY_ENTRIES = int(os.getenv("MAX_HISTORY_ENTRIES", "10"))
    DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"
    
    # Web Scraping Configuration
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", "50000"))
    USE_ENHANCED_SCRAPER = os.getenv("USE_ENHANCED_SCRAPER", "true").lower() == "true"
    ENABLE_SCRAPER_FALLBACK = os.getenv("ENABLE_SCRAPER_FALLBACK", "true").lower() == "true"
    
    # RAG Configuration
    RAG_SEARCH_TIMEOUT = int(os.getenv("RAG_SEARCH_TIMEOUT", "10"))
    ENABLE_RAG_SEARCH = os.getenv("ENABLE_RAG_SEARCH", "true").lower() == "true"
    RAG_SEARCH_NPROBE = int(os.getenv("RAG_SEARCH_NPROBE", "5"))
    
    # Performance Configuration
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "1000"))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
    TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "5"))
    
    @classmethod
    def validate_config(cls):
        """Validate critical configuration on startup"""
        errors = []
        
        # Validate OpenAI API Key
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is missing")
        elif cls.OPENAI_API_KEY.strip() != cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY contains leading/trailing whitespace")
        elif len(cls.OPENAI_API_KEY) < 20:
            errors.append("OPENAI_API_KEY appears to be too short")
        elif not cls.OPENAI_API_KEY.startswith("sk-"):
            errors.append("OPENAI_API_KEY format appears invalid (should start with 'sk-')")
        
        # Validate Milvus Configuration
        if not cls.MILVUS_HOST:
            errors.append("MILVUS_HOST is missing")
        if not cls.MILVUS_TOKEN:
            errors.append("MILVUS_TOKEN is missing")
        
        # Log validation results
        if errors:
            logger.error("Configuration validation failed:")
            for error in errors:
                logger.error(f"  - {error}")
            raise ValueError(f"Configuration validation failed: {'; '.join(errors)}")
        else:
            logger.info("✅ Configuration validation passed")
            logger.info(f"  - OpenAI API Key: {cls.OPENAI_API_KEY[:10]}...{cls.OPENAI_API_KEY[-4:]}")
            logger.info(f"  - Milvus URI: {cls.MILVUS_HOST}")
            logger.info(f"  - Collection: {cls.MILVUS_COLLECTION_NAME}")
    
    @classmethod
    def get_sanitized_config(cls):
        """Get configuration with sensitive data masked for logging"""
        return {
            "openai_api_key_length": len(cls.OPENAI_API_KEY),
            "openai_api_key_preview": f"{cls.OPENAI_API_KEY[:10]}...{cls.OPENAI_API_KEY[-4:]}" if cls.OPENAI_API_KEY else "NOT_SET",
            "openai_model": cls.OPENAI_MODEL,
            "embedding_model": cls.EMBEDDING_MODEL,
            "milvus_uri": cls.MILVUS_HOST,
            "milvus_collection": cls.MILVUS_COLLECTION_NAME,
            "max_history": cls.MAX_HISTORY_ENTRIES,
            "debug_mode": cls.DEBUG_MODE
        } 