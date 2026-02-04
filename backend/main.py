"""FastAPI main application for Customer Support Agent."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from backend.database import init_db
from backend.routers import boss, client
from backend.config import FRONTEND_DIR, BASE_DIR

# Initialize FastAPI app
app = FastAPI(
    title="Customer Support Agent",
    description="AI-powered customer support with RAG, escalation, and feedback",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(boss.router, prefix="/api")
app.include_router(client.router, prefix="/api")


# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database tables on startup."""
    init_db()


# Health check
@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "customer-support-agent"}


# Serve static files
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    
    # Serve index.html at root
    @app.get("/")
    async def serve_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
    
    # Serve boss dashboard
    @app.get("/boss")
    @app.get("/boss/")
    async def serve_boss_dashboard():
        return FileResponse(str(FRONTEND_DIR / "boss" / "dashboard.html"))
    
    # Serve client chat
    @app.get("/chat")
    @app.get("/chat/")
    async def serve_client_chat():
        return FileResponse(str(FRONTEND_DIR / "client" / "chat.html"))


# Run with: uvicorn backend.main:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
