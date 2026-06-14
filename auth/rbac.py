import os
from datetime import datetime, timedelta
from typing import Optional
from functools import wraps

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from database.connection import get_db
from database.models import User

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "aegis-jwt-secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MIN = int(os.getenv("JWT_EXPIRATION_MINUTES", "480"))

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
security = HTTPBearer(auto_error=False)

ROLE_HIERARCHY = {
    "admin": 100,
    "leadership": 80,
    "reviewer": 60,
    "contracts_admin": 50,
    "om_processor": 40,
}

ROLE_PERMISSIONS = {
    "admin": ["*"],
    "leadership": ["dashboard:read", "analytics:read", "orders:read", "validations:read"],
    "reviewer": ["dashboard:read", "orders:read", "orders:review", "validations:read", "validations:approve"],
    "contracts_admin": ["dashboard:read", "orders:read", "orders:create", "orders:edit", "validations:read", "validations:run", "contracts:manage"],
    "om_processor": ["dashboard:read", "orders:read", "orders:create", "orders:edit", "validations:read", "validations:run", "documents:upload"],
}


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MIN)
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
        username: str = payload.get("sub")
        if not username:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_role(*allowed_roles):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user: User = kwargs.get("current_user")
            if not user:
                for v in kwargs.values():
                    if isinstance(v, User):
                        user = v
                        break
            if not user or user.role not in allowed_roles:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def has_permission(user: User, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(user.role, [])
    return "*" in perms or permission in perms
