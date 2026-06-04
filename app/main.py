import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.health_routes import router as health_router
from app.api.routes import router as api_router
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.logging import setup_logging
from app.core.middleware import RequestContextMiddleware
from app.models.schemas import ErrorResponse
from app.services.ingestion import seed_pos_transactions

settings = get_settings()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level)
    if os.environ.get("TESTING") != "1":
        async with AsyncSessionLocal() as session:
            await seed_pos_transactions(session)
            await session.commit()
    logger.info("API started")
    yield


app = FastAPI(title="Store Intelligence Platform", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.add_middleware(RequestContextMiddleware)
app.include_router(api_router)
app.include_router(health_router)


@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception):
    trace_id = getattr(request.state, "trace_id", None)
    logger.exception("unhandled", extra={"trace_id": trace_id})
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(error="internal_error", detail="Unexpected error", trace_id=trace_id).model_dump(),
    )


@app.get("/")
async def root():
    return {"service": "Store Intelligence Platform", "docs": "/docs", "health": "/health"}
