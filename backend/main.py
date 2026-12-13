import os
import sys
import uvicorn

# Ensure backend directory is in sys.path
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from core.sqlite_db import SQLiteDB
from google.adk.cli.fast_api import get_fast_api_app
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi import Request
from services import school_service
from routers import school
from routers import chat
from dotenv import load_dotenv
import time

load_dotenv(os.path.join(AGENT_DIR, ".env"))

# Configure allowed origins for CORS
ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS", 
    "http://localhost:5500,http://127.0.0.1:5500,http://localhost:7860,http://127.0.0.1:7860,http://localhost:8080,http://127.0.0.1:8080"
).split(",")

SERVE_WEB_INTERFACE = True

# Create app via ADK wrapper (ADK configures CORS with allow_origins automatically)
app = get_fast_api_app(
    agents_dir=AGENT_DIR,
    allow_origins=ALLOWED_ORIGINS,
    web=SERVE_WEB_INTERFACE,
)

# Add security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Add request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# Add GZIP compression for responses
app.add_middleware(GZipMiddleware, minimum_size=1000)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Include routers
app.include_router(school.router, prefix="/schools", tags=["School Content"])
app.include_router(chat.router, tags=["AI Chat"])

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": time.time()}

# Mount frontend static directory
FRONTEND_DIR = os.path.join(os.path.dirname(AGENT_DIR), "frontend")
if os.path.exists(FRONTEND_DIR):
    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    workers = int(os.environ.get("WORKERS", 1))
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=port,
        workers=workers,
        log_level="info",
        access_log=True
    )
