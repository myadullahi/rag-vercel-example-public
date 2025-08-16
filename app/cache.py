import hashlib
import json
import time
import logging
from typing import Dict, Any, Optional
from functools import wraps
import uuid

logger = logging.getLogger(__name__)

class Cache:
    """Request-scoped cache for performance optimization - NO cross-user data leakage"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        self.max_size = max_size
        self.ttl = ttl  # Time to live in seconds
        # Use request-scoped storage
        self._request_caches = {}
    
    def _get_request_cache(self, request_id: str = None) -> Dict:
        """Get or create request-scoped cache context"""
        if not request_id:
            # Generate a unique request ID for this session
            request_id = str(uuid.uuid4())
        
        if request_id not in self._request_caches:
            self._request_caches[request_id] = {
                'request_id': request_id,
                'cache': {},
                'timestamps': {},
                'created_at': time.time(),
                'last_accessed': time.time()
            }
            logger.info(f"Created new request cache context: {request_id}")
        
        # Update last accessed time
        self._request_caches[request_id]['last_accessed'] = time.time()
        return self._request_caches[request_id]
    
    def _cleanup_old_caches(self):
        """Clean up old request caches to prevent memory leaks"""
        current_time = time.time()
        expired_caches = []
        
        for request_id, cache_data in self._request_caches.items():
            # Remove caches older than 1 hour
            if current_time - cache_data['last_accessed'] > 3600:
                expired_caches.append(request_id)
        
        for request_id in expired_caches:
            del self._request_caches[request_id]
            logger.info(f"Cleaned up expired request cache: {request_id}")
    
    def _generate_key(self, *args, **kwargs) -> str:
        """Generate a cache key from function arguments"""
        # Create a string representation of the arguments
        key_data = str(args) + str(sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, key: str, request_id: str = None) -> Optional[Any]:
        """Get a value from request-scoped cache"""
        try:
            self._cleanup_old_caches()
            cache_data = self._get_request_cache(request_id)
            cache = cache_data['cache']
            timestamps = cache_data['timestamps']
            
            if key in cache:
                # Check if the item has expired
                if time.time() - timestamps[key] > self.ttl:
                    # Remove expired item
                    del cache[key]
                    del timestamps[key]
                    return None
                return cache[key]
            return None
        except Exception as e:
            logger.error(f"Error getting from request-scoped cache: {e}")
            return None
    
    def set(self, key: str, value: Any, request_id: str = None) -> None:
        """Set a value in request-scoped cache"""
        try:
            self._cleanup_old_caches()
            cache_data = self._get_request_cache(request_id)
            cache = cache_data['cache']
            timestamps = cache_data['timestamps']
            
            # Remove oldest items if cache is full
            if len(cache) >= self.max_size:
                if timestamps:
                    oldest_key = min(timestamps.keys(), key=lambda k: timestamps[k])
                    del cache[oldest_key]
                    del timestamps[oldest_key]
            
            cache[key] = value
            timestamps[key] = time.time()
            
            logger.debug(f"Cached item in request {cache_data['request_id']}: {key}")
        except Exception as e:
            logger.error(f"Error setting in request-scoped cache: {e}")
    
    def clear(self, request_id: str = None) -> None:
        """Clear cache for current request only"""
        try:
            cache_data = self._get_request_cache(request_id)
            cache_data['cache'].clear()
            cache_data['timestamps'].clear()
            logger.info(f"Cleared cache for request {cache_data['request_id']}")
        except Exception as e:
            logger.error(f"Error clearing request-scoped cache: {e}")
    
    def size(self, request_id: str = None) -> int:
        """Get current cache size for current request"""
        try:
            cache_data = self._get_request_cache(request_id)
            return len(cache_data['cache'])
        except Exception as e:
            logger.error(f"Error getting request-scoped cache size: {e}")
            return 0
    
    def get_request_info(self, request_id: str = None) -> Dict:
        """Get current request cache context information for debugging"""
        try:
            cache_data = self._get_request_cache(request_id)
            return {
                'request_id': cache_data['request_id'],
                'created_at': cache_data['created_at'],
                'cache_size': len(cache_data['cache']),
                'session_isolated': True,
                'total_active_caches': len(self._request_caches)
            }
        except Exception as e:
            logger.error(f"Error getting request cache info: {e}")
            return {'error': str(e)}

# Request-scoped cache instance
cache = Cache()

def cached(ttl: int = 3600):
    """Decorator to cache function results in request-scoped cache"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            key = f"{func.__name__}:{cache._generate_key(*args, **kwargs)}"
            
            # Try to get from request-scoped cache
            cached_result = cache.get(key)
            if cached_result is not None:
                logger.info(f"Request-scoped cache hit for {func.__name__}")
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache.set(key, result)
            logger.info(f"Request-scoped cache miss for {func.__name__}, cached result")
            return result
        return wrapper
    return decorator

def cache_embeddings(func):
    """Specialized decorator for embedding functions with request-scoped extended TTL"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Generate cache key based on text content
        if args and isinstance(args[0], (str, list)):
            text_content = args[0] if isinstance(args[0], str) else ' '.join(args[0])
            key = f"embeddings:{hashlib.md5(text_content.encode()).hexdigest()}"
            
            # Use extended TTL for embeddings (24 hours) but request-scoped
            extended_cache = Cache(ttl=86400)  # 24 hours
            
            cached_result = extended_cache.get(key)
            if cached_result is not None:
                logger.info("Request-scoped cache hit for embeddings (extended TTL)")
                return cached_result
            
            result = func(*args, **kwargs)
            extended_cache.set(key, result)
            logger.info("Request-scoped cache miss for embeddings, cached result with extended TTL")
            return result
        else:
            # Fallback for non-string/list inputs or if no args
            logger.warning("Request-scoped embeddings cache skipped due to invalid input type.")
            return func(*args, **kwargs)
    return wrapper

def cache_product_detection(func):
    """Specialized decorator for product detection functions"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Generate cache key based on content and URL
        # Handle both positional and keyword arguments safely
        content = ""
        url = ""
        
        # Try to get content from args (skip self for instance methods)
        if len(args) > 1:
            content = str(args[1])  # content is usually the second argument
        elif 'content' in kwargs:
            content = str(kwargs['content'])
            
        # Try to get URL from kwargs
        if 'url' in kwargs:
            url = str(kwargs['url'])
        
        # Create cache key
        key = f"product_detection:{hashlib.md5((str(content) + str(url)).encode()).hexdigest()}"
        
        cached_result = cache.get(key)
        if cached_result is not None:
            logger.info("Cache hit for product detection")
            return cached_result
        
        result = func(*args, **kwargs)
        cache.set(key, result)
        logger.info("Cache miss for product detection, cached result")
        return result
    return wrapper 