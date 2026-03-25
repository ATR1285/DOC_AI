"""
JWT Auth routes — login, token verification with rate limiting and audit logging.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy.orm import Session
import bcrypt
import uuid

from config import settings
from database import get_db
from database.models import User, AuditLog

router = APIRouter(prefix="/api/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ── Rate Limiter (in-memory, per IP+email) ────────────────────────────────────
_failed_attempts: dict[str, list[datetime]] = defaultdict(list)
MAX_ATTEMPTS = 5
WINDOW_MINUTES = 5
LOCKOUT_MINUTES = 15


def _check_rate_limit(key: str) -> None:
    """Raise 429 if too many recent failures."""
    now = datetime.utcnow()
    window_start = now - timedelta(minutes=WINDOW_MINUTES)
    _failed_attempts[key] = [t for t in _failed_attempts[key] if t > window_start]
    if len(_failed_attempts[key]) >= MAX_ATTEMPTS:
        oldest = _failed_attempts[key][0]
        unlock_at = oldest + timedelta(minutes=LOCKOUT_MINUTES)
        wait_sec = int((unlock_at - now).total_seconds())
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed attempts. Try again in {wait_sec // 60}m {wait_sec % 60}s.",
        )


def _record_failure(key: str) -> None:
    _failed_attempts[key].append(datetime.utcnow())


def _clear_failures(key: str) -> None:
    _failed_attempts.pop(key, None)


# ── Schemas ───────────────────────────────────────────────────────────────────
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    user_id: str
    full_name: str


class TokenData(BaseModel):
    user_id: Optional[str] = None
    role: Optional[str] = None


# ── Helpers ───────────────────────────────────────────────────────────────────
def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.user_id == user_id).first()
    if not user or not user.is_active:
        raise credentials_exception
    return user


def require_role(*roles: str):
    """Dependency factory — raises 403 if user's role is not in the allowed list."""
    def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return _check


def _write_audit(db: Session, action: str, details: dict, user_id: str = "anonymous") -> None:
    try:
        log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            action=action,
            details=details,
        )
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()


# ── Routes ────────────────────────────────────────────────────────────────────
@router.post("/login", response_model=Token)
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{form_data.username}"

    _check_rate_limit(rate_key)

    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        _record_failure(rate_key)
        _write_audit(db, "LOGIN_FAILED", {
            "email": form_data.username,
            "ip": client_ip,
            "attempts": len(_failed_attempts[rate_key])
        })
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    _clear_failures(rate_key)
    user.last_login = datetime.utcnow()
    db.commit()

    _write_audit(db, "LOGIN_SUCCESS", {"email": user.email, "ip": client_ip}, user_id=user.user_id)

    token = create_access_token({"sub": str(user.user_id), "role": user.role})
    return Token(
        access_token=token,
        token_type="bearer",
        role=user.role,
        user_id=str(user.user_id),
        full_name=user.full_name,
    )


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "user_id": current_user.user_id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "departments": current_user.departments,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None
    }
