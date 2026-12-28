from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.constants import APP_VERSION
from app.core.lifespan import lifespan
from app.core.logging import configure_logging
from app.core.middleware import request_observability_middleware


def create_app() -> FastAPI:
    configure_logging()

    app = FastAPI(
        title="LeiaNota API",
        description="Backend modular para upload, busca semantica e chat RAG com fontes.",
        version=APP_VERSION,
        lifespan=lifespan,
        debug=settings.DEBUG,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-API-Key",
            "X-Tenant-ID",
            "X-User-ID",
            "X-User-Roles",
        ],
    )
    app.middleware("http")(request_observability_middleware)
    app.include_router(api_router)
    _mount_frontend(app)

    return app


def _mount_frontend(app: FastAPI) -> None:
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    index = dist / "index.html"
    if not index.is_file():
        return
    assets = dist / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")

    api_prefixes = (
        "health", "ready", "auth", "organizations", "documents",
        "search", "chat", "ingestion", "metrics", "docs", "redoc",
        "openapi.json",
    )

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str) -> FileResponse:
        if full_path.split("/", 1)[0] in api_prefixes:
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (dist / full_path).resolve()
        if full_path and candidate.is_file() and dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)
