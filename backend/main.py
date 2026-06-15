import json

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.core.config import settings
from app.api.feature_flags import router as flags_router
from app.api.remote_configs import router as configs_router
from app.api.segments import router as segments_router
from app.api.audit_logs import router as audit_logs_router
from app.websocket.manager import manager

app = FastAPI(
    title=settings.app_name,
    description="Self-hosted feature flag and remote configuration engine",
    version="1.0.0",
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# REST routers
# ---------------------------------------------------------------------------
app.include_router(flags_router,      prefix="/api/v1")
app.include_router(configs_router,    prefix="/api/v1")
app.include_router(segments_router,   prefix="/api/v1")
app.include_router(audit_logs_router, prefix="/api/v1")


# ---------------------------------------------------------------------------
# WebSocket endpoint
# Clients connect to ws://localhost:8000/ws and receive push events whenever
# a flag, config, or segment is mutated.
#
# Message format:
#   { "event": "TOGGLE" | "CREATE" | "UPDATE" | "DELETE" | ...,
#     "entity_type": "feature_flag" | "remote_config" | "segment",
#     "data": { ...serialised entity... } }
# ---------------------------------------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Greet the new client with the current connection count
        await websocket.send_text(json.dumps({
            "event": "CONNECTED",
            "data": {"connections": manager.connection_count},
        }))
        # Keep the connection alive — the client just listens for broadcasts.
        # receive_text() blocks until the client sends something or disconnects.
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/", tags=["Health"])
def health():
    return {"status": "ok", "app": settings.app_name}