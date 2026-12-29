"""Main FastAPI Application Entry Point for GDAnalyzer."""
import sys
from pathlib import Path
# Ensure backend directory is in sys.path so modules and backend can be imported smoothly
BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import os
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from backend.database.connection import init_db
from backend.database.repository import seed_initial_data_if_empty, claim_orphaned_rows

from backend.api.auth import router as auth_router, require_user
from backend.api.dashboard import router as dashboard_router
from backend.api.sessions import router as sessions_router
from backend.api.participants import router as participants_router
from backend.api.evaluation import router as evaluation_router
from backend.api.reports import router as reports_router
from backend.api.history import router as history_router
from backend.api.settings import router as settings_router

app = FastAPI(
    title="GDAnalyzer API",
    description="Enterprise AI-Based Group Discussion Evaluation System Backend",
    version="2.0.0"
)

# Enable CORS for React frontend & external calls
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("GDA_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)
app.include_router(dashboard_router, dependencies=[Depends(require_user)])
app.include_router(sessions_router, dependencies=[Depends(require_user)])
app.include_router(participants_router, dependencies=[Depends(require_user)])
app.include_router(evaluation_router, dependencies=[Depends(require_user)])
app.include_router(reports_router, dependencies=[Depends(require_user)])
app.include_router(history_router, dependencies=[Depends(require_user)])
app.include_router(settings_router, dependencies=[Depends(require_user)])

@app.on_event("startup")
def on_startup():
    init_db()
    seed_initial_data_if_empty()
    claim_orphaned_rows()

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "GDAnalyzer FastAPI Backend",
        "version": "2.0.0",
        "database": "SQLite (PostgreSQL Ready)",
        "ai_engine": "Sentence Transformers, Faster-Whisper, VADER, OpenCV"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
