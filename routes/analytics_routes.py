"""
GrowthPilot AI — Marketing Analytics Dashboard Routes
======================================================
Comprehensive analytics with charts and date filtering.
"""

import json
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Request, Query
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func

from database.db import get_db
from services.auth_service import get_current_user
from models.user import User
from models.analytics import AnalyticsMetric
from models.campaign import Campaign
from models.lead import Lead
from models.activity import ActivityLog

router = APIRouter(prefix="/analytics", tags=["Analytics"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def analytics_page(
    request: Request,
    date_from: str = None,
    date_to: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render the analytics dashboard."""
    # Parse date range
    try:
        start_date = datetime.strptime(date_from, "%Y-%m-%d").date() if date_from else date.today() - timedelta(days=30)
        end_date = datetime.strptime(date_to, "%Y-%m-%d").date() if date_to else date.today()
    except ValueError:
        start_date = date.today() - timedelta(days=30)
        end_date = date.today()

    # Query metrics
    metrics = (
        db.query(AnalyticsMetric)
        .filter(
            AnalyticsMetric.user_id == current_user.id,
            AnalyticsMetric.date >= start_date,
            AnalyticsMetric.date <= end_date,
        )
        .order_by(AnalyticsMetric.date.asc())
        .all()
    )

    # Organize metrics by type
    metrics_by_type = {}
    for m in metrics:
        if m.metric_type not in metrics_by_type:
            metrics_by_type[m.metric_type] = []
        metrics_by_type[m.metric_type].append(m.to_dict())

    # Campaign stats
    total_campaigns = db.query(Campaign).filter(Campaign.user_id == current_user.id).count()
    active_campaigns = db.query(Campaign).filter(Campaign.user_id == current_user.id, Campaign.status == "active").count()

    # Lead stats
    total_leads = db.query(Lead).filter(Lead.user_id == current_user.id).count()
    hot_leads = db.query(Lead).filter(Lead.user_id == current_user.id, Lead.status == "hot").count()

    return templates.TemplateResponse(
        request=request,
        name="modules/analytics.html",
        context={
            "request": request,
            "current_user": current_user,
            "active_page": "analytics",
            "metrics_json": json.dumps(metrics_by_type),
            "date_from": start_date.isoformat(),
            "date_to": end_date.isoformat(),
            "total_campaigns": total_campaigns,
            "active_campaigns": active_campaigns,
            "total_leads": total_leads,
            "hot_leads": hot_leads,
        },
    )


@router.get("/data")
async def analytics_data(
    request: Request,
    metric_type: str = Query(None),
    date_from: str = Query(None),
    date_to: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """API endpoint for chart data."""
    try:
        start_date = datetime.strptime(date_from, "%Y-%m-%d").date() if date_from else date.today() - timedelta(days=30)
        end_date = datetime.strptime(date_to, "%Y-%m-%d").date() if date_to else date.today()
    except ValueError:
        start_date = date.today() - timedelta(days=30)
        end_date = date.today()

    query = db.query(AnalyticsMetric).filter(
        AnalyticsMetric.user_id == current_user.id,
        AnalyticsMetric.date >= start_date,
        AnalyticsMetric.date <= end_date,
    )

    if metric_type:
        query = query.filter(AnalyticsMetric.metric_type == metric_type)

    metrics = query.order_by(AnalyticsMetric.date.asc()).all()

    return JSONResponse({
        "success": True,
        "data": [m.to_dict() for m in metrics],
    })
