from datetime import datetime, timedelta, timezone
import hmac
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

bearer = HTTPBearer(auto_error=False)
DEMO_USERS = {"operator": "incident-demo"}

def login(username: str, password: str) -> str:
    if DEMO_USERS.get(username) != password:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return jwt.encode({"sub": username, "role": "operator", "exp": datetime.now(timezone.utc) + timedelta(hours=8)}, settings.jwt_secret, algorithm="HS256")

def require_operator(creds: HTTPAuthorizationCredentials | None = Depends(bearer), x_api_key: str | None = None):
    # API-key service authentication for metric ingest, signed JWT for operator actions.
    from fastapi import Request
    if creds:
        try:
            payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
            if payload.get("role") == "operator": return payload
        except jwt.PyJWTError: pass
    raise HTTPException(status_code=401, detail="Bearer operator token required")

def verify_api_key(value: str | None):
    if not value or not hmac.compare_digest(value, settings.api_key):
        raise HTTPException(status_code=401, detail="Valid X-API-Key required")
