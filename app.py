"""
GrowthPilot AI — Application Entry Point
==========================================
Main FastAPI application config, router registration, static mounting, and lifecycle events.
"""

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from config.settings import settings
from database.db import init_db

# Import all routers
from routes.auth import router as auth_router
from routes.dashboard import router as dashboard_router
from routes.campaigns import router as campaigns_router
from routes.personas import router as personas_router
from routes.social import router as social_router
from routes.emails import router as emails_router
from routes.ads import router as ads_router
from routes.seo import router as seo_router
from routes.competitor import router as competitor_router
from routes.brand import router as brand_router
from routes.landing import router as landing_router
from routes.funnel import router as funnel_router
from routes.reviews import router as reviews_router
from routes.leads import router as leads_router
from routes.assistant import router as assistant_router
from routes.reports import router as reports_router
from routes.analytics_routes import router as analytics_router
from routes.recommendations import router as recommendations_router
from routes.trends import router as trends_router
from routes.calendar import router as calendar_router
from routes.documents import router as documents_router
from routes.knowledge import router as knowledge_router

app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# ── Middleware ───────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,
)

# ── Static Files ─────────────────────────────────────────────────────
# Mount the static files directory (CSS, JS, Images)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Startup & Database Init ──────────────────────────────────────────
@app.on_event("startup")
def startup_event():
    """Run database initializations and seed data on startup."""
    print("[*] Initializing database...")
    init_db()
    # Create required directories if they don't exist
    settings.upload_path
    settings.reports_path
    settings.faiss_path
    print("[OK] GrowthPilot AI services started successfully.")

# ── Auth Redirection Routes ──────────────────────────────────────────
# Redirect browser paths from root/convenience endpoints to correct auth router endpoints
@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse("static/favicon.ico")

@app.get("/login", include_in_schema=False)
async def login_redirect():
    return RedirectResponse(url="/auth/login")

@app.get("/signup", include_in_schema=False)
async def signup_redirect():
    return RedirectResponse(url="/auth/signup")

@app.get("/logout", include_in_schema=False)
async def logout_redirect():
    return RedirectResponse(url="/auth/logout")

# ── Register Routers ─────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(campaigns_router)
app.include_router(personas_router)
app.include_router(social_router)
app.include_router(emails_router)
app.include_router(ads_router)
app.include_router(seo_router)
app.include_router(competitor_router)
app.include_router(brand_router)
app.include_router(landing_router)
app.include_router(funnel_router)
app.include_router(reviews_router)
app.include_router(leads_router)
app.include_router(assistant_router)
app.include_router(reports_router)
app.include_router(analytics_router)
app.include_router(recommendations_router)
app.include_router(trends_router)
app.include_router(calendar_router)
app.include_router(documents_router)
app.include_router(knowledge_router)

# ── Main Entry ───────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
