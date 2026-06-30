"""
GrowthPilot AI — Customer Review Analyzer Routes
==================================================
Upload CSV of reviews, analyze sentiment & emotion with HF models.
"""

import io
import csv
import json
import traceback
from datetime import datetime
from fastapi import APIRouter, Depends, Request, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import get_current_user
from services.hf_service import hf_service
from models.user import User
from models.activity import ActivityLog

router = APIRouter(prefix="/reviews", tags=["Reviews"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def reviews_page(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """Render the review analyzer page."""
    return templates.TemplateResponse(
        request=request,
        name="modules/reviews.html",
        context={"request": request, "current_user": current_user, "active_page": "reviews"},
    )


@router.post("/analyze")
async def analyze_reviews(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Read CSV file, run sentiment and emotion analysis on each review."""
    try:
        # Read CSV
        content = await file.read()
        try:
            decoded = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                decoded = content.decode("utf-8")
            except UnicodeDecodeError:
                decoded = content.decode("cp1252", errors="replace")
        reader = csv.DictReader(io.StringIO(decoded))

        # Find the review column (try common names)
        fieldnames = reader.fieldnames or []
        review_col = None
        for col in fieldnames:
            if col.lower().strip() in ("review", "reviews", "text", "comment", "feedback", "content"):
                review_col = col
                break
        if not review_col and fieldnames:
            review_col = fieldnames[0]

        if not review_col:
            return JSONResponse({"success": False, "error": "Could not find a review column in CSV"}, status_code=400)

        reviews = []
        for row in reader:
            text = row.get(review_col, "").strip()
            if text:
                reviews.append(text)

        if not reviews:
            return JSONResponse({"success": False, "error": "No reviews found in the CSV"}, status_code=400)

        # Limit to 100 reviews for performance
        reviews = reviews[:100]

        # Batch analyze reviews using Hugging Face service
        sentiments_list = []
        emotions_list = []

        try:
            sentiments_list = hf_service.analyze_sentiment(reviews)
        except Exception:
            traceback.print_exc()
            sentiments_list = [{"label": "Neutral", "score": 0.5} for _ in reviews]

        try:
            emotions_list = hf_service.detect_emotion(reviews)
        except Exception:
            traceback.print_exc()
            emotions_list = [{"emotion": "neutral", "scores": {}} for _ in reviews]

        # Analyze each review
        results = []
        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
        emotion_counts = {}

        for i, text in enumerate(reviews):
            s_res = sentiments_list[i] if i < len(sentiments_list) else {"label": "neutral", "score": 0.5}
            e_res = emotions_list[i] if i < len(emotions_list) else {"emotion": "neutral", "scores": {}}

            sentiment = s_res.get("label", "neutral").lower()
            sentiment_score = s_res.get("score", 0.5)

            emotion = e_res.get("emotion", "neutral").lower()
            emotion_score = 0.5
            if e_res.get("scores") and e_res.get("emotion"):
                emotion_score = e_res["scores"].get(e_res["emotion"], 0.5)

            # Normalize sentiment labels
            if sentiment in ("positive", "pos", "label_2", "5 stars", "4 stars"):
                sentiment = "positive"
            elif sentiment in ("negative", "neg", "label_0", "1 star", "2 stars"):
                sentiment = "negative"
            else:
                sentiment = "neutral"

            sentiment_counts[sentiment] += 1
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1

            results.append({
                "text": text[:300],
                "sentiment": sentiment,
                "sentiment_score": round(sentiment_score, 3),
                "emotion": emotion,
                "emotion_score": round(emotion_score, 3),
            })

        total = len(results)
        summary = {
            "total_reviews": total,
            "positive": sentiment_counts["positive"],
            "negative": sentiment_counts["negative"],
            "neutral": sentiment_counts["neutral"],
            "positive_pct": round(sentiment_counts["positive"] / total * 100, 1) if total else 0,
            "negative_pct": round(sentiment_counts["negative"] / total * 100, 1) if total else 0,
            "neutral_pct": round(sentiment_counts["neutral"] / total * 100, 1) if total else 0,
            "emotion_distribution": emotion_counts,
        }

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="analyzed",
            description=f"Analyzed {total} customer reviews",
            module="reviews",
        )
        db.add(activity)
        db.commit()

        return JSONResponse({
            "success": True,
            "summary": summary,
            "reviews": results,
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)
