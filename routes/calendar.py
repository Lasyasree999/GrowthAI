"""
GrowthPilot AI — AI Content Calendar Routes
=============================================
Generate content calendars with AI for multiple platforms.
"""

import json
import csv
import io
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.content import GeneratedContent
from models.activity import ActivityLog

router = APIRouter(prefix="/calendar", tags=["Calendar"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def calendar_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render the content calendar page."""
    # Get previously generated calendars
    calendars = (
        db.query(GeneratedContent)
        .filter(GeneratedContent.user_id == current_user.id, GeneratedContent.content_type == "calendar")
        .order_by(GeneratedContent.created_at.desc())
        .limit(10)
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="modules/calendar.html",
        context={
            "request": request,
            "current_user": current_user,
            "active_page": "calendar",
            "calendars": calendars,
        },
    )


@router.post("/generate")
async def generate_calendar(
    request: Request,
    topic: str = Form(...),
    duration: str = Form("7"),
    platforms: list = Form([]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate an AI content calendar."""
    try:
        # Parse form data
        form_data = await request.form()
        platform_list = form_data.getlist("platforms")
        if not platform_list:
            platform_list = ["Instagram", "LinkedIn"]

        days = int(duration) if duration.isdigit() else 7
        if days not in (7, 14, 30):
            days = 7

        input_data = {
            "topic": topic,
            "duration_days": days,
            "platforms": platform_list,
        }

        # Generate via Groq
        try:
            calendar_data = groq_service.generate_content_calendar(input_data)
            if isinstance(calendar_data, str):
                calendar_data = json.loads(calendar_data) if calendar_data.strip().startswith("[") or calendar_data.strip().startswith("{") else None
        except Exception:
            calendar_data = None

        # Fallback calendar generation
        if not calendar_data or not isinstance(calendar_data, (list, dict)):
            calendar_data = []
            content_types = ["Educational Post", "Behind the Scenes", "User Story", "Tips & Tricks", "Industry News", "Product Showcase", "Poll/Question", "Motivational Quote", "Case Study", "How-To Guide"]
            start_date = datetime.now()

            for i in range(days):
                day_date = start_date + timedelta(days=i)
                day_entry = {
                    "day": i + 1,
                    "date": day_date.strftime("%Y-%m-%d"),
                    "weekday": day_date.strftime("%A"),
                    "posts": [],
                }

                for platform in platform_list:
                    content_type = content_types[i % len(content_types)]
                    post = {
                        "platform": platform,
                        "content_type": content_type,
                        "topic_summary": f"{content_type}: {topic} — Day {i + 1}",
                        "best_time": "10:00 AM" if platform in ("LinkedIn", "Facebook") else "12:00 PM",
                        "hashtags": [f"#{topic.replace(' ', '')}", f"#{platform.lower()}", "#marketing", "#growth"],
                    }
                    day_entry["posts"].append(post)

                calendar_data.append(day_entry)

        # Handle dict format from AI
        if isinstance(calendar_data, dict):
            calendar_data = calendar_data.get("calendar", calendar_data.get("days", [calendar_data]))

        # Save to database
        saved_content = GeneratedContent(
            user_id=current_user.id,
            content_type="calendar",
            title=f"Content Calendar: {topic} ({days} days)",
            platform=", ".join(platform_list),
            input_data=json.dumps(input_data),
            content=json.dumps(calendar_data),
        )
        db.add(saved_content)
        db.commit()
        db.refresh(saved_content)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated {days}-day content calendar for {topic}",
            module="calendar",
        )
        db.add(activity)
        db.commit()

        return JSONResponse({
            "success": True,
            "calendar": calendar_data,
            "content_id": saved_content.id,
            "platforms": platform_list,
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@router.get("/export/{content_id}/csv")
async def export_csv(
    content_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export content calendar as CSV."""
    content = db.query(GeneratedContent).filter(
        GeneratedContent.id == content_id,
        GeneratedContent.user_id == current_user.id,
    ).first()

    if not content:
        return JSONResponse({"success": False, "error": "Calendar not found"}, status_code=404)

    try:
        calendar_data = json.loads(content.content)
    except (json.JSONDecodeError, TypeError):
        return JSONResponse({"success": False, "error": "Invalid calendar data"}, status_code=400)

    # Build CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Day", "Date", "Weekday", "Platform", "Content Type", "Topic", "Best Time", "Hashtags"])

    for day in calendar_data:
        if isinstance(day, dict):
            for post in day.get("posts", []):
                writer.writerow([
                    day.get("day", ""),
                    day.get("date", ""),
                    day.get("weekday", ""),
                    post.get("platform", ""),
                    post.get("content_type", ""),
                    post.get("topic_summary", ""),
                    post.get("best_time", ""),
                    " ".join(post.get("hashtags", [])),
                ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=content_calendar_{content_id}.csv"},
    )
