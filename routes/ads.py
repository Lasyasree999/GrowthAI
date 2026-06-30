"""
GrowthPilot AI — Advertisement Generator Routes
=================================================
AI-powered ad copy generation for all major advertising platforms.
"""

from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.content import GeneratedContent
from models.activity import ActivityLog
import json
import traceback

router = APIRouter(prefix="/ads", tags=["Advertisements"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def ads_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the advertisement generator page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "ad",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/ads.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "ads",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_ad(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI-powered ad copy."""
    try:
        form = await request.form()
        platform = form.get("platform", "").strip()
        product = form.get("product", "").strip()
        audience = form.get("audience", "").strip()
        budget = form.get("budget", "").strip()
        goal = form.get("goal", "").strip()

        if not platform or not product:
            return JSONResponse(
                {"success": False, "error": "Platform and product are required."},
                status_code=400,
            )

        import urllib.parse
        
        # Build poster design prompt
        sd_prompt = (
            f"A high-quality advertising poster for {product} on {platform}, "
            f"target audience: {audience}, budget level: {budget}, goal: {goal}, "
            f"professional marketing graphic, clean typography layout, sleek modern branding design, "
            f"creative studio visual, 8k resolution, photorealistic commercial art"
        )
        quoted_prompt = urllib.parse.quote(sd_prompt)
        image_url = f"https://image.pollinations.ai/p/{quoted_prompt}?width=1024&height=1024&nologo=true"
        
        result = {
            "image_url": image_url,
            "prompt": sd_prompt,
            "platform": platform,
            "product": product,
            "audience": audience,
            "budget": budget,
            "goal": goal
        }

        # Save to database
        input_data = json.dumps({
            "platform": platform,
            "product": product,
            "audience": audience,
            "budget": budget,
            "goal": goal,
        })
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="ad",
            title=f"{platform} Ad — {product[:80]}",
            platform=platform,
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated {platform} ad copy for {product[:60]}",
            module="ads",
            ip_address=request.client.host if request.client else None,
        )
        db.add(activity)
        db.commit()

        return JSONResponse(
            {
                "success": True,
                "result": result if isinstance(result, dict) else {"content": result},
                "content_id": content_record.id,
            }
        )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            {"success": False, "error": str(e)}, status_code=500
        )


@router.get("/history")
async def ad_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return ad history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "ad",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_ad(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an ad content item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "ad",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "Ad deleted"})
