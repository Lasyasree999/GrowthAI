"""
GrowthPilot AI — Authentication Routes
========================================
Login, signup, logout, forgot-password, profile.
"""

import json
from datetime import datetime
from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import hash_password, verify_password, create_access_token, get_current_user
from models.user import User
from models.activity import ActivityLog

router = APIRouter(prefix="/auth", tags=["Authentication"])
templates = Jinja2Templates(directory="templates")


# ─────────────────────────── LOGIN ───────────────────────────

@router.get("/login")
async def login_page(request: Request):
    """Render login form."""
    return templates.TemplateResponse(request=request, name="auth/login.html", context={"request": request})


@router.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Validate credentials, create JWT, set cookie, redirect."""
    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={"request": request, "error": "Invalid email or password"},
        )

    if not user.is_active:
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={"request": request, "error": "Account is disabled. Contact administrator."},
        )

    # Create JWT token
    token = create_access_token(data={"sub": str(user.id), "email": user.email})

    # Log activity
    activity = ActivityLog(
        user_id=user.id,
        action="login",
        description=f"User logged in",
        module="auth",
    )
    db.add(activity)
    db.commit()

    # Set cookie and redirect
    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=86400,
        samesite="lax",
    )
    return response


# ─────────────────────────── SIGNUP ───────────────────────────

@router.get("/signup")
async def signup_page(request: Request):
    """Render signup form."""
    return templates.TemplateResponse(request=request, name="auth/signup.html", context={"request": request})


@router.post("/signup")
async def signup(
    request: Request,
    full_name: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    company: str = Form(""),
    db: Session = Depends(get_db),
):
    """Create a new user account."""
    # Validation
    if password != confirm_password:
        return templates.TemplateResponse(
            request=request,
            name="auth/signup.html",
            context={"request": request, "error": "Passwords do not match"},
        )

    if len(password) < 6:
        return templates.TemplateResponse(
            request=request,
            name="auth/signup.html",
            context={"request": request, "error": "Password must be at least 6 characters"},
        )

    # Check existing user
    existing_email = db.query(User).filter(User.email == email).first()
    if existing_email:
        return templates.TemplateResponse(
            request=request,
            name="auth/signup.html",
            context={"request": request, "error": "Email already registered"},
        )

    existing_username = db.query(User).filter(User.username == username).first()
    if existing_username:
        return templates.TemplateResponse(
            request=request,
            name="auth/signup.html",
            context={"request": request, "error": "Username already taken"},
        )

    # Create user
    new_user = User(
        full_name=full_name,
        username=username,
        email=email,
        password_hash=hash_password(password),
        company=company if company else None,
        role="analyst",
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Log activity
    activity = ActivityLog(
        user_id=new_user.id,
        action="signup",
        description="New account created",
        module="auth",
    )
    db.add(activity)
    db.commit()

    return RedirectResponse(url="/auth/login?registered=1", status_code=302)


# ─────────────────────────── LOGOUT ───────────────────────────

@router.get("/logout")
async def logout(request: Request):
    """Clear cookie and redirect to login."""
    response = RedirectResponse(url="/auth/login", status_code=302)
    response.delete_cookie("access_token")
    return response


# ─────────────────────────── FORGOT PASSWORD ───────────────────────────

@router.get("/forgot-password")
async def forgot_password_page(request: Request):
    """Render forgot password form."""
    return templates.TemplateResponse(request=request, name="auth/forgot_password.html", context={"request": request})


@router.post("/forgot-password")
async def forgot_password(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db),
):
    """Placeholder for password reset — acknowledges the request."""
    user = db.query(User).filter(User.email == email).first()
    # Always show success to avoid email enumeration
    return templates.TemplateResponse(
        request=request,
        name="auth/forgot_password.html",
        context={
            "request": request,
            "success": "If an account exists with that email, a reset link has been sent.",
        },
    )


# ─────────────────────────── PROFILE ───────────────────────────

@router.get("/profile")
async def profile_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render profile page."""
    return templates.TemplateResponse(
        request=request,
        name="auth/profile.html",
        context={"request": request, "current_user": current_user, "active_page": "profile"},
    )


@router.post("/profile")
async def update_profile(
    request: Request,
    full_name: str = Form(...),
    username: str = Form(...),
    company: str = Form(""),
    phone: str = Form(""),
    bio: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update user profile."""
    # Check username uniqueness (exclude current user)
    existing = db.query(User).filter(User.username == username, User.id != current_user.id).first()
    if existing:
        return templates.TemplateResponse(
            request=request,
            name="auth/profile.html",
            context={"request": request, "current_user": current_user, "active_page": "profile", "error": "Username already taken"},
        )

    current_user.full_name = full_name
    current_user.username = username
    current_user.company = company if company else None
    current_user.phone = phone if phone else None
    current_user.bio = bio if bio else None
    current_user.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(current_user)

    # Log activity
    activity = ActivityLog(
        user_id=current_user.id,
        action="updated",
        description="Profile updated",
        module="auth",
    )
    db.add(activity)
    db.commit()

    return templates.TemplateResponse(
        request=request,
        name="auth/profile.html",
        context={"request": request, "current_user": current_user, "active_page": "profile", "success": "Profile updated successfully"},
    )
