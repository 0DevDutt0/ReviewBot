from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from reviewbot.persistence.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="ReviewBot API",
    description="Autonomous AI code review API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["health"])
async def health() -> dict:
    return {"status": "ok", "service": "reviewbot"}


from reviewbot.api.routers import codebase, reviews, webhook  # noqa: E402

app.include_router(reviews.router, prefix="/api/v1")
app.include_router(codebase.router, prefix="/api/v1")
app.include_router(webhook.router, prefix="/webhook")
