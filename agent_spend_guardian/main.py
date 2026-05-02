from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import stripe

from agent_spend_guardian.config import settings
from agent_spend_guardian.database import engine, Base
from agent_spend_guardian.routers import auth, costs, budgets, subscriptions

stripe.api_key = settings.stripe_secret_key


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title="AI Agent Spend Guardian",
    description="Real-time cost monitoring for AI agent deployments",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(costs.router, prefix="/costs", tags=["costs"])
app.include_router(budgets.router, prefix="/budgets", tags=["budgets"])
app.include_router(subscriptions.router, prefix="/subscriptions", tags=["subscriptions"])


@app.get("/")
async def root():
    return {
        "message": "AI Agent Spend Guardian API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"}
    )
