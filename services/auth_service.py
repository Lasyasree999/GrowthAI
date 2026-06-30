"""
GrowthPilot AI — Authentication Service
=========================================
Handles password hashing, JWT token creation/verification,
user extraction from requests, and role-based access control.
"""

from datetime import datetime, timedelta
from functools import wraps
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from config.settings import settings
from database.db import get_db
from models.user import User

import logging

logger = logging.getLogger(__name__)

# ── Password hashing context ────────────────────────────────────────
_pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Password utilities ──────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt.

    Args:
        password: The plain-text password to hash.

    Returns:
        The bcrypt hash string.
    """
    return _pwd_ctx.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain-text password against a bcrypt hash.

    Args:
        plain:  The plain-text candidate.
        hashed: The stored bcrypt hash.

    Returns:
        True if the password matches, False otherwise.
    """
    try:
        return _pwd_ctx.verify(plain, hashed)
    except Exception as exc:
        logger.warning("Password verification error: %s", exc)
        return False


# ── JWT utilities ────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT access token.

    The token payload is a *copy* of ``data`` with an ``exp`` claim
    added.  The signing key and algorithm come from application settings.

    Args:
        data:          Arbitrary claims to embed (e.g. ``{"sub": "user@x.com"}``).
        expires_delta: Optional custom lifetime; defaults to
                       ``settings.ACCESS_TOKEN_EXPIRE_MINUTES``.

    Returns:
        The encoded JWT string.
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta
        if expires_delta
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token.

    Args:
        token: The raw JWT string.

    Returns:
        The decoded payload dict on success, or ``None`` if the token
        is invalid / expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return payload
    except JWTError as exc:
        logger.debug("JWT verification failed: %s", exc)
        return None
    except Exception as exc:
        logger.warning("Unexpected token verification error: %s", exc)
        return None


# ── FastAPI dependencies ─────────────────────────────────────────────

async def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency that extracts and validates the authenticated user.

    Token lookup order:
    1. Cookie named ``access_token``
    2. ``Authorization: Bearer <token>`` header

    If no valid token is found or the user does not exist, the response
    is either:
    * A redirect to ``/login`` for browser requests (Accept: text/html), or
    * An HTTP 401 JSON error for API requests.

    Returns:
        The authenticated :class:`User` ORM instance.
    """
    token: Optional[str] = None

    # 1. Try cookie
    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        # Clean any quotes (due to cookie RFC encoding of spaces/special chars)
        cookie_token = cookie_token.strip('"\'')
        # Cookie value may be prefixed with "Bearer "
        token = cookie_token.removeprefix("Bearer ").strip()

    # 2. Fallback to Authorization header
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header:
            auth_header = auth_header.strip('"\'')
            if auth_header.lower().startswith("bearer "):
                token = auth_header[7:].strip()

    # No token at all → reject
    if not token:
        return _auth_failure(request, "Not authenticated")

    # Decode
    payload = verify_token(token)
    if payload is None:
        return _auth_failure(request, "Invalid or expired token")

    # Extract identifier
    user_identifier: Optional[str] = payload.get("sub")
    if user_identifier is None:
        return _auth_failure(request, "Token payload missing subject")

    # Look up user by ID if it's numeric, otherwise by email or username
    user = None
    if user_identifier.isdigit():
        user = db.query(User).filter(User.id == int(user_identifier)).first()
    
    if user is None:
        user = db.query(User).filter(User.email == user_identifier).first()
    if user is None:
        user = db.query(User).filter(User.username == user_identifier).first()

    if user is None:
        return _auth_failure(request, "User not found")

    if not user.is_active:
        return _auth_failure(request, "User account is deactivated")

    return user


def _auth_failure(request: Request, detail: str):
    """Return an appropriate error for unauthenticated requests.

    Browser-like clients (Accept: text/html) are redirected to /login;
    API clients receive a 401 JSON response.
    """
    accept = request.headers.get("Accept", "")
    if "text/html" in accept:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            detail=detail,
            headers={"Location": "/login"},
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


# ── Role-based access control ───────────────────────────────────────

def require_role(*roles: str):
    """Dependency factory that restricts access to users with specific roles.

    Usage in a route::

        @router.get("/admin/dashboard")
        async def admin_dashboard(
            user: User = Depends(require_role("admin", "marketing_manager")),
        ):
            ...

    Args:
        *roles: One or more role names that are permitted access.

    Returns:
        A FastAPI dependency that resolves to the authenticated
        :class:`User` if their role is in *roles*, or raises HTTP 403.
    """

    async def _role_checker(
        request: Request,
        db: Session = Depends(get_db),
    ) -> User:
        user = await get_current_user(request, db)

        if user.role not in roles:
            logger.warning(
                "Access denied for user %s (role=%s). Required: %s",
                user.email,
                user.role,
                roles,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(roles)}",
            )
        return user

    return _role_checker


# ── Optional: convenience wrapper that never redirects ───────────────

async def get_current_user_optional(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Like :func:`get_current_user` but returns ``None`` instead of
    raising when no valid credentials are present.  Useful for pages
    that work for both authenticated and anonymous visitors.
    """
    try:
        return await get_current_user(request, db)
    except HTTPException:
        return None
