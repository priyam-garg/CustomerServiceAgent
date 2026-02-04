"""Authentication utilities."""
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .config import BOSS_USERNAME, BOSS_PASSWORD

# Simple token store (in production, use Redis or database)
active_tokens: Dict[str, Dict] = {}

security = HTTPBearer(auto_error=False)


def create_boss_token(username: str) -> str:
    """Create a new token for boss."""
    token = secrets.token_urlsafe(32)
    active_tokens[token] = {
        "username": username,
        "role": "boss",
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(hours=24)
    }
    return token


def verify_boss_login(username: str, password: str) -> Optional[str]:
    """Verify boss credentials and return token."""
    if username == BOSS_USERNAME and password == BOSS_PASSWORD:
        return create_boss_token(username)
    return None


def verify_token(token: str) -> Optional[Dict]:
    """Verify a token and return user info."""
    if token not in active_tokens:
        return None
    
    token_data = active_tokens[token]
    
    # Check expiration
    if datetime.utcnow() > token_data["expires_at"]:
        del active_tokens[token]
        return None
    
    return token_data


def get_current_boss(credentials: HTTPAuthorizationCredentials = Security(security)) -> Dict:
    """Dependency to verify boss authentication."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    token_data = verify_token(credentials.credentials)
    
    if not token_data:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    if token_data["role"] != "boss":
        raise HTTPException(status_code=403, detail="Boss access required")
    
    return token_data


def revoke_token(token: str) -> bool:
    """Revoke a token (logout)."""
    if token in active_tokens:
        del active_tokens[token]
        return True
    return False
