"""
GrowthPilot AI — Dashboard Routes
===================================
Main dashboard with KPIs, charts, recent activity, and quick actions.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import get_current_user
from models.user import User
from models.campaign import Campaign
from models.lead import Lead
from models.content import GeneratedContent
from models.activity import ActivityLog
from models.report import Report

router = APIRouter(tags=["Dashboard"])
templates = Jinja2Templates(directory="templates")


@router.get("/", include_in_schema=False)
async def root():
    """Redirect root to dashboard."""
    return RedirectResponse(url="/dashboard", status_code=302)


@router.get("/dashboard")
async def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render the main dashboard."""
    # ── Time-based greeting ──
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 17:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    # ── KPI Queries ──
    total_campaigns = db.query(Campaign).filter(Campaign.user_id == current_user.id).count()
    active_leads = db.query(Lead).filter(Lead.user_id == current_user.id).count()
    content_generated = db.query(GeneratedContent).filter(GeneratedContent.user_id == current_user.id).count()
    total_reports = db.query(Report).filter(Report.user_id == current_user.id).count()

    hot_leads = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "hot").count()
    warm_leads = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "warm").count()
    cold_leads = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "cold").count()

    # ── Campaign status counts ──
    draft_campaigns = db.query(Campaign).filter(Campaign.user_id == current_user.id, Campaign.status == "draft").count()
    active_campaigns = db.query(Campaign).filter(Campaign.user_id == current_user.id, Campaign.status == "active").count()
    completed_campaigns = db.query(Campaign).filter(Campaign.user_id == current_user.id, Campaign.status == "completed").count()

    # ── Recent Activities ──
    recent_activities = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == current_user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(10)
        .all()
    )

    context = {
        "request": request,
        "current_user": current_user,
        "active_page": "dashboard",
        "greeting": greeting,
        "total_campaigns": total_campaigns,
        "active_leads": active_leads,
        "content_generated": content_generated,
        "total_reports": total_reports,
        "hot_leads": hot_leads,
        "warm_leads": warm_leads,
        "cold_leads": cold_leads,
        "draft_campaigns": draft_campaigns,
        "active_campaigns": active_campaigns,
        "completed_campaigns": completed_campaigns,
        "recent_activities": recent_activities,
    }

    return templates.TemplateResponse(request=request, name="dashboard/index.html", context=context)
