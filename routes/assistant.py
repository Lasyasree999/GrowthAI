"""
GrowthPilot AI — AI Marketing Assistant Routes
================================================
Chat-based marketing AI assistant powered by Groq.
"""

import json
from datetime import datetime
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.chat import ChatHistory
from models.activity import ActivityLog
from utils.helpers import generate_session_id

router = APIRouter(prefix="/assistant", tags=["Assistant"])
templates = Jinja2Templates(directory="templates")

SYSTEM_PROMPT = """You are GrowthPilot AI, an expert marketing assistant for enterprise growth marketing.
You specialize in:
- Digital marketing strategy and campaign planning
- Content marketing, SEO, and social media strategies
- Lead generation and conversion optimization
- Email marketing and automation
- Data-driven marketing analytics and KPI tracking
- Brand positioning and competitive analysis
- Growth hacking techniques and A/B testing
- Budget allocation and ROI optimization

Provide actionable, data-backed recommendations. Use specific examples and frameworks.
Be concise but thorough. Format responses with clear headings and bullet points when appropriate.
Always think from a growth marketing perspective."""


@router.get("/")
async def assistant_page(
    request: Request,
    session_id: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render the AI assistant chat interface."""
    # Get or create session
    if not session_id:
        session_id = generate_session_id()

    # Load chat history for this session
    chat_history = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == current_user.id, ChatHistory.session_id == session_id)
        .order_by(ChatHistory.created_at.asc())
        .all()
    )

    # Get list of sessions for sidebar
    sessions = (
        db.query(ChatHistory.session_id)
        .filter(ChatHistory.user_id == current_user.id)
        .distinct()
        .all()
    )
    session_ids = [s[0] for s in sessions if s[0]]

    return templates.TemplateResponse(
        request=request,
        name="modules/assistant.html",
        context={
            "request": request,
            "current_user": current_user,
            "active_page": "assistant",
            "session_id": session_id,
            "chat_history": chat_history,
            "sessions": session_ids,
        },
    )


@router.post("/chat")
async def chat(
    request: Request,
    message: str = Form(...),
    session_id: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send message and get AI response."""
    try:
        # Save user message
        user_msg = ChatHistory(
            user_id=current_user.id,
            session_id=session_id,
            role="user",
            message=message,
        )
        db.add(user_msg)
        db.commit()

        # Build conversation context (last 20 messages)
        history = (
            db.query(ChatHistory)
            .filter(ChatHistory.user_id == current_user.id, ChatHistory.session_id == session_id)
            .order_by(ChatHistory.created_at.desc())
            .limit(20)
            .all()
        )
        history.reverse()

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for msg in history:
            messages.append({"role": msg.role, "content": msg.message})

        # Get AI response
        try:
            ai_response = groq_service.chat_completion(messages)
            response_text = ai_response if isinstance(ai_response, str) else ai_response.get("content", "I apologize, I couldn't generate a response.")
        except Exception as e:
            response_text = f"I'm currently experiencing connectivity issues. Please try again in a moment. (Error: {str(e)[:100]})"

        # Save assistant response
        assistant_msg = ChatHistory(
            user_id=current_user.id,
            session_id=session_id,
            role="assistant",
            message=response_text,
        )
        db.add(assistant_msg)
        db.commit()

        # Log activity (only first message in session)
        msg_count = db.query(ChatHistory).filter(
            ChatHistory.user_id == current_user.id,
            ChatHistory.session_id == session_id,
        ).count()

        if msg_count <= 2:
            activity = ActivityLog(
                user_id=current_user.id,
                action="created",
                description="Started new AI assistant conversation",
                module="assistant",
            )
            db.add(activity)
            db.commit()

        return JSONResponse({
            "success": True,
            "response": response_text,
            "result": response_text,
            "session_id": session_id,
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)
