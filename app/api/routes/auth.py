from fastapi import APIRouter, Depends, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import TenantContext, require_authenticated_context
from app.api.schemas.auth import LoginRequest, MeResponse, RegisterRequest, TokenResponse
from app.core.config import settings
from app.db.session import get_db_session
from app.services.identity import authenticate_user, register_user_with_organization


router = APIRouter(prefix="/auth", tags=["Auth"])


def _session_response(payload: dict, status_code: int) -> JSONResponse:
    """Return the token payload and set the httpOnly session cookie.

    The browser UI authenticates with the cookie only, so the JWT never
    touches localStorage (where any script could read it). The token stays
    in the JSON body for API clients that use the Authorization header.
    SameSite=Lax keeps the cookie off cross-site POSTs.
    """
    response = JSONResponse(
        content=jsonable_encoder(payload),
        status_code=status_code,
    )
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=payload["access_token"],
        max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
    return response


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    request: RegisterRequest,
    session: AsyncSession = Depends(get_db_session),
):
    payload = await register_user_with_organization(
        session=session,
        email=request.email,
        password=request.password,
        full_name=request.full_name,
        organization_name=request.organization_name,
    )
    return _session_response(payload, status_code=201)


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_db_session),
):
    payload = await authenticate_user(
        session=session,
        email=request.email,
        password=request.password,
        organization_id=request.organization_id,
    )
    return _session_response(payload, status_code=200)


@router.post("/logout", status_code=204)
async def logout():
    response = Response(status_code=204)
    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
    return response


@router.get("/me", response_model=MeResponse)
async def me(context: TenantContext = Depends(require_authenticated_context)):
    return {
        "user_id": context.user_id or "",
        "email": context.email or "",
        "full_name": context.full_name,
        "organizations": [
            {"organization_id": organization_id, "role": role}
            for organization_id, role in sorted(context.memberships.items())
        ],
    }
