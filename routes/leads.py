"""
GrowthPilot AI — Lead Scoring Engine Routes
=============================================
Add, score, list, filter, and manage leads.
"""

import json
from datetime import datetime
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc

from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.lead import Lead
from models.activity import ActivityLog

router = APIRouter(prefix="/leads", tags=["Leads"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def leads_page(
    request: Request,
    status: str = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all leads with optional filtering and sorting."""
    query = db.query(Lead).filter(Lead.user_id == current_user.id)

    # Filter by status
    if status and status in ("cold", "warm", "hot"):
        query = query.filter(Lead.status == status)

    # Sorting
    sort_col = getattr(Lead, sort_by, Lead.created_at)
    if sort_order == "asc":
        query = query.order_by(asc(sort_col))
    else:
        query = query.order_by(desc(sort_col))

    leads = query.all()

    # Stats
    total = db.query(Lead).filter(Lead.user_id == current_user.id).count()
    hot = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "hot").count()
    warm = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "warm").count()
    cold = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "cold").count()

    return templates.TemplateResponse(
        request=request,
        name="modules/leads.html",
        context={
            "request": request,
            "current_user": current_user,
            "active_page": "leads",
            "leads": leads,
            "total": total,
            "hot": hot,
            "warm": warm,
            "cold": cold,
            "filter_status": status,
            "sort_by": sort_by,
            "sort_order": sort_order,
        },
    )


@router.post("/add")
async def add_lead(
    request: Request,
    name: str = Form(...),
    email: str = Form(""),
    company: str = Form(""),
    source: str = Form("organic"),
    notes: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a new lead and score it with AI."""
    try:
        # Call AI for lead scoring
        lead_data = {
            "name": name,
            "email": email,
            "company": company,
            "source": source,
            "notes": notes,
        }

        try:
            score_result = groq_service.score_lead(lead_data)
            ai_score = float(score_result.get("score", 50))
            ai_probability = float(score_result.get("probability", 0.5))
            ai_priority = score_result.get("priority", "medium")
            ai_status = score_result.get("status", "warm")
            ai_notes = score_result.get("analysis", "")
        except Exception:
            # Fallback scoring based on heuristics
            ai_score = 50.0
            ai_probability = 0.5
            ai_priority = "medium"
            ai_status = "warm"
            ai_notes = ""

            if email and company:
                ai_score += 20
                ai_probability += 0.15
            if source in ("referral", "organic"):
                ai_score += 10
                ai_probability += 0.1
            if notes and len(notes) > 50:
                ai_score += 10

            if ai_score >= 80:
                ai_status = "hot"
                ai_priority = "high"
            elif ai_score >= 50:
                ai_status = "warm"
                ai_priority = "medium"
            else:
                ai_status = "cold"
                ai_priority = "low"

            ai_probability = min(ai_probability, 1.0)

        # Create lead
        new_lead = Lead(
            user_id=current_user.id,
            name=name,
            email=email if email else None,
            company=company if company else None,
            source=source,
            score=round(ai_score, 1),
            status=ai_status,
            probability=round(ai_probability, 2),
            priority=ai_priority,
            notes=notes if notes else ai_notes,
            meta_data=json.dumps({"ai_analysis": ai_notes}) if ai_notes else None,
        )
        db.add(new_lead)
        db.commit()
        db.refresh(new_lead)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="created",
            description=f"Added new lead: {name} (Score: {ai_score})",
            module="leads",
        )
        db.add(activity)
        db.commit()

        return JSONResponse({
            "success": True,
            "lead": new_lead.to_dict(),
            "message": f"Lead '{name}' added with score {ai_score}",
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)
