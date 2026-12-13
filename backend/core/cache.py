"""Caching utilities for performance optimization"""
from datetime import datetime, timedelta
from typing import Any, Optional, Callable
from functools import wraps
import json
import hashlib

class CacheManager:
    """Simple in-memory cache (use Redis in production)"""
    
    _cache = {}
    _cache_ttl = {}
    
    @staticmethod
    def get(key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in CacheManager._cache:
            # Check if expired
            if key in CacheManager._cache_ttl:
                if datetime.now() > CacheManager._cache_ttl[key]:
                    del CacheManager._cache[key]
                    del CacheManager._cache_ttl[key]
                    return None
            return CacheManager._cache[key]
        return None
    
    @staticmethod
    def set(key: str, value: Any, ttl_seconds: int = 300):
        """Set value in cache with TTL"""
        CacheManager._cache[key] = value
        CacheManager._cache_ttl[key] = datetime.now() + timedelta(seconds=ttl_seconds)
    
    @staticmethod
    def delete(key: str):
        """Delete key from cache"""
        if key in CacheManager._cache:
            del CacheManager._cache[key]
        if key in CacheManager._cache_ttl:
            del CacheManager._cache_ttl[key]
    
    @staticmethod
    def clear():
        """Clear all cache"""
        CacheManager._cache.clear()
        CacheManager._cache_ttl.clear()
    
    @staticmethod
    def invalidate_pattern(pattern: str):
        """Invalidate all keys matching pattern"""
        keys_to_delete = [key for key in CacheManager._cache.keys() if pattern in key]
        for key in keys_to_delete:
            CacheManager.delete(key)

def cache_result(ttl_seconds: int = 300, key_prefix: str = ""):
    """Decorator to cache function results"""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{hashlib.md5(str(args).encode() + str(kwargs).encode()).hexdigest()}"
            
            # Try to get from cache
            cached = CacheManager.get(cache_key)
            if cached is not None:
                return cached
            
            # Execute function
            result = func(*args, **kwargs)
            
            # Store in cache
            CacheManager.set(cache_key, result, ttl_seconds)
            return result
        return wrapper
    return decorator
