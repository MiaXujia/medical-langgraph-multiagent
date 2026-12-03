"""
FastAPI application entry point.

Provides REST API for the clinical decision pipeline.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import router
from ..services.graphrag_service import get_graphrag_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    graphrag_service = get_graphrag_service()
    graphrag_service.connect()
    try:
        yield
    finally:
        graphrag_service.close()

app = FastAPI(
    title="Multi-Agent Clinical Medicine Intelligent Assistant",
    description=(
        "Enterprise-grade multi-agent assistant for clinical medicine workflows. "
        "Five specialized agents collaborate through a LangGraph pipeline: "
        "Intake, Diagnosis, Treatment, Coding, and Audit."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "clinical-medical-assistant", "version": "1.0.0"}
