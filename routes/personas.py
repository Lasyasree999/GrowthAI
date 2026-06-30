"""
GrowthPilot AI — Customer Persona Builder Routes
==================================================
AI-powered customer persona generation and management.
"""

from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.persona import Persona
from models.activity import ActivityLog
import json
import traceback

router = APIRouter(prefix="/personas", tags=["Personas"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def personas_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the persona builder page."""
    history = (
        db.query(Persona)
        .filter(Persona.user_id == current_user.id)
        .order_by(Persona.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/personas.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "personas",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_persona(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate an AI-powered customer persona."""
    try:
        form = await request.form()
        age = form.get("age", "").strip()
        gender = form.get("gender", "").strip()
        location = form.get("location", "").strip()
        profession = form.get("profession", "").strip()
        income = form.get("income", "").strip()
        interests = form.get("interests", "").strip()
        goals = form.get("goals", "").strip()

        if not profession:
            return JSONResponse(
                {"success": False, "error": "Profession is required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.generate_persona(
            age=age,
            gender=gender,
            location=location,
            profession=profession,
            income=income,
            interests=interests,
            goals=goals,
        )

        # Save to database
        persona = Persona(
            user_id=current_user.id,
            name=f"{profession} Persona — {location or 'Global'}",
            age=age,
            gender=gender,
            location=location,
            profession=profession,
            income=income,
            interests=interests,
            goals=goals,
            persona_data=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(persona)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated customer persona for {profession}",
            module="personas",
            ip_address=request.client.host if request.client else None,
        )
        db.add(activity)
        db.commit()

        return JSONResponse(
            {
                "success": True,
                "result": result if isinstance(result, dict) else {"content": result},
                "persona_id": persona.id,
            }
        )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            {"success": False, "error": str(e)}, status_code=500
        )


@router.get("/history")
async def persona_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return persona history as JSON."""
    personas = (
        db.query(Persona)
        .filter(Persona.user_id == current_user.id)
        .order_by(Persona.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [p.to_dict() for p in personas]})


@router.delete("/{persona_id}")
async def delete_persona(
    persona_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a persona."""
    persona = (
        db.query(Persona)
        .filter(Persona.id == persona_id, Persona.user_id == current_user.id)
        .first()
    )
    if not persona:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(persona)
    db.commit()
    return JSONResponse({"success": True, "message": "Persona deleted"})
