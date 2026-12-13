from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.api.routes import (
    auth,
    conversations,
    investigations,
    issues,
    knowledge,
    ownership,
    product_requirements,
    users,
)
from app.core.config import settings
from app.db.session import get_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.validate_runtime_security()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Autonomous AI Product and Engineering Agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(issues.router)
app.include_router(conversations.router)
app.include_router(investigations.router)
app.include_router(product_requirements.router)
app.include_router(knowledge.router)
app.include_router(ownership.router)


@app.get("/")
def root():
    return {
        "message": "Welcome to ResolveAI",
        "status": "running",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
    }


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "connected",
            "database": "resolveai",
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
