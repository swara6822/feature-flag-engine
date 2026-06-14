from fastapi import FastAPI

from app.core.config import settings
from app.api.feature_flags import router as flags_router
from app.api.remote_configs import router as configs_router
from app.api.segments import router as segments_router
from app.api.audit_logs import router as audit_logs_router

app = FastAPI(
    title=settings.app_name,
    description="Self-hosted feature flag and remote configuration engine",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Routers — all mounted under /api/v1
# ---------------------------------------------------------------------------
app.include_router(flags_router,       prefix="/api/v1")
app.include_router(configs_router,     prefix="/api/v1")
app.include_router(segments_router,    prefix="/api/v1")
app.include_router(audit_logs_router,  prefix="/api/v1")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/", tags=["Health"])
def health():
    return {"status": "ok", "app": settings.app_name}