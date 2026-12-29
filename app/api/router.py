from fastapi import APIRouter

from app.api.routes import (
    auth,
    billing,
    chat,
    documents,
    health,
    ingestion,
    metrics,
    organizations,
    payables,
    search,
)


api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(billing.router)
api_router.include_router(organizations.router)
api_router.include_router(ingestion.router)
api_router.include_router(documents.router)
api_router.include_router(payables.router)
api_router.include_router(search.router)
api_router.include_router(chat.router)
api_router.add_api_route("/metrics", metrics.metrics, methods=["GET"], tags=["Observability"])
