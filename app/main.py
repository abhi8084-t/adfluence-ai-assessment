"""
app/main.py
FastAPI application entry point.
Registers all routers and configures middleware.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.challenge_1.routes.compliance_routes import router as compliance_router
from app.challenge_2.routes.optimizer_routes import router as optimizer_router
from app.common.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="Influencer AI API",
    description="NLP Compliance Pipeline + Campaign Optimizer",
    version="1.0.0",
)

# Allow Streamlit UI (localhost:8501) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(compliance_router)
app.include_router(optimizer_router)


@app.get("/", tags=["Root"])
def root() -> dict:
    return {"message": "Influencer AI API is running", "docs": "/docs"}


@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Influencer AI API started")