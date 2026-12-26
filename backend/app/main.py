"""
MediCall AI - FastAPI application entrypoint.

Wires together the database, all API routers, and startup behavior. Run
locally with:

    uvicorn app.main:app --reload

Then visit http://localhost:8000/docs for interactive Swagger UI.
"""

import logging
import secrets

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    analysis_routes,
    call_routes,
    chat_routes,
    customer_routes,
    notification_routes,
    order_routes,
    rag_routes,
    report_routes,
)
from app.config import get_settings
from app.database import init_db
from app.services.rag_service import index_knowledge_base, is_index_empty

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("medicall.main")

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "Chat support automation for online pharmacy / medicine delivery. "
        "Handles post-delivery confirmation calls, issue classification, and "
        "pharmacist/human handoff — without ever giving medical advice."
    ),
    version="1.0.0",
)



@app.middleware("http")
async def require_staff_key(request: Request, call_next):
    """Everything under /api needs the staff key, except a customer's own chat link."""
    path = request.url.path
    if path.startswith(f"{settings.api_v1_prefix}/") and not path.startswith(f"{settings.api_v1_prefix}/chat/t/"):
        if request.method != "OPTIONS":
            if not settings.staff_key:
                return JSONResponse({"detail": "STAFF_KEY is not configured on the server."}, status_code=503)
            sent = request.headers.get("x-staff-key", "")
            if not secrets.compare_digest(sent.encode(), settings.staff_key.encode()):
                return JSONResponse({"detail": "Staff sign-in required."}, status_code=401)
    return await call_next(request)


# Added after the check above so that its refusals still carry CORS headers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Staff-Key"],
)

# --- Routers ---
api_prefix = settings.api_v1_prefix
app.include_router(customer_routes.router, prefix=api_prefix)
app.include_router(order_routes.router, prefix=api_prefix)
app.include_router(call_routes.router, prefix=api_prefix)
app.include_router(chat_routes.router, prefix=api_prefix)
app.include_router(analysis_routes.router, prefix=api_prefix)
app.include_router(analysis_routes.analysis_read_router, prefix=api_prefix)
app.include_router(rag_routes.router, prefix=api_prefix)
app.include_router(report_routes.router, prefix=api_prefix)
app.include_router(notification_routes.router, prefix=api_prefix)


@app.on_event("startup")
def on_startup() -> None:
    """Create DB tables if they don't exist yet (MVP-friendly, no Alembic required)."""
    logger.info("Starting %s (env=%s)", settings.app_name, settings.app_env)
    init_db()
    if is_index_empty():
        logger.info("RAG collection is empty - auto-indexing knowledge_base (handles ephemeral disks).")
        index_knowledge_base()
    model = "OpenAI" if settings.llm_enabled else "Gemini" if settings.gemini_enabled else "keyword rules only"
    logger.info("Messages are sorted with: %s | SMTP enabled: %s", model, settings.smtp_enabled)


@app.get("/", tags=["Health"])
def root():
    """Basic health check / landing route."""
    return {
        "service": settings.app_name,
        "status": "ok",
        "docs": "/docs",
        "model_enabled": settings.llm_enabled or settings.gemini_enabled,
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
