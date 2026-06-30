"""
GrowthPilot AI — Campaign Strategy Generator Routes
=====================================================
AI-powered marketing campaign strategy creation and management.
"""

from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.campaign import Campaign
from models.activity import ActivityLog
import json
import traceback

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def campaigns_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the campaign strategy generator page."""
    history = (
        db.query(Campaign)
        .filter(Campaign.user_id == current_user.id)
        .order_by(Campaign.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/campaigns.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "campaigns",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_campaign(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate an AI-powered campaign strategy."""
    try:
        form = await request.form()
        business_name = form.get("business_name", "").strip()
        product = form.get("product", "").strip()
        industry = form.get("industry", "").strip()
        target_audience = form.get("target_audience", "").strip()
        goal = form.get("goal", "").strip()
        budget = form.get("budget", "").strip()
        platform = form.get("platform", "").strip()

        if not business_name or not product:
            return JSONResponse(
                {"success": False, "error": "Business name and product are required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.generate_campaign_strategy(
            business_name=business_name,
            product=product,
            industry=industry,
            target_audience=target_audience,
            goal=goal,
            budget=budget,
            platform=platform,
        )

        # Save to database
        campaign = Campaign(
            user_id=current_user.id,
            name=f"{business_name} — {product} Campaign",
            business_name=business_name,
            product=product,
            industry=industry,
            target_audience=target_audience,
            goal=goal,
            budget=float(budget) if budget else None,
            platform=platform,
            strategy=json.dumps(result) if isinstance(result, dict) else result,
            status="draft",
        )
        db.add(campaign)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated campaign strategy for {business_name} — {product}",
            module="campaigns",
            ip_address=request.client.host if request.client else None,
        )
        db.add(activity)
        db.commit()

        return JSONResponse(
            {
                "success": True,
                "result": result if isinstance(result, dict) else {"content": result},
                "campaign_id": campaign.id,
            }
        )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            {"success": False, "error": str(e)}, status_code=500
        )


@router.get("/history")
async def campaign_history(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return campaign history as JSON."""
    campaigns = (
        db.query(Campaign)
        .filter(Campaign.user_id == current_user.id)
        .order_by(Campaign.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [c.to_dict() for c in campaigns]})


@router.delete("/{campaign_id}")
async def delete_campaign(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a campaign."""
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
        .first()
    )
    if not campaign:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(campaign)
    db.commit()
    return JSONResponse({"success": True, "message": "Campaign deleted"})
