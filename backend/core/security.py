"""Security utilities for the application"""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional
from functools import wraps
from fastapi import HTTPException, Request
import re

class SecurityManager:
    """Handles security operations"""
    
    # Rate limiting storage (in production, use Redis)
    _rate_limit_store = {}
    
    @staticmethod
    def sanitize_input(text: str) -> str:
        """Sanitize user input to prevent XSS and injection attacks"""
        if not text:
            return ""
        # Remove potentially dangerous characters
        text = re.sub(r'[<>\"\'%;()&+]', '', text)
        return text.strip()
    
    @staticmethod
    def validate_content_type(content_type: str) -> bool:
        """Validate content type"""
        allowed_types = ['homework', 'notes', 'announcement', 'assignment', 'exam', 'event']
        return content_type.lower() in allowed_types
    
    @staticmethod
    def hash_api_key(api_key: str) -> str:
        """Hash API key for secure storage"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    @staticmethod
    def generate_token() -> str:
        """Generate secure random token"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def check_rate_limit(identifier: str, max_requests: int = 100, window_seconds: int = 60) -> bool:
        """Check if request is within rate limit"""
        now = datetime.now()
        
        if identifier not in SecurityManager._rate_limit_store:
            SecurityManager._rate_limit_store[identifier] = []
        
        # Clean old requests
        SecurityManager._rate_limit_store[identifier] = [
            req_time for req_time in SecurityManager._rate_limit_store[identifier]
            if now - req_time < timedelta(seconds=window_seconds)
        ]
        
        # Check limit
        if len(SecurityManager._rate_limit_store[identifier]) >= max_requests:
            return False
        
        SecurityManager._rate_limit_store[identifier].append(now)
        return True

def rate_limit(max_requests: int = 100, window_seconds: int = 60):
    """Rate limiting decorator"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request = kwargs.get('request') or next((arg for arg in args if isinstance(arg, Request)), None)
            if request:
                client_ip = request.client.host
                if not SecurityManager.check_rate_limit(client_ip, max_requests, window_seconds):
                    raise HTTPException(status_code=429, detail="Too many requests")
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def validate_input(func):
    """Input validation decorator"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Validate string inputs
        for key, value in kwargs.items():
            if isinstance(value, str):
                kwargs[key] = SecurityManager.sanitize_input(value)
        return await func(*args, **kwargs)
    return wrapper
