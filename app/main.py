import logging

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.routes import router
from app.core.config import settings
from app.core.logging import SafeRequestLoggingMiddleware
from app.core.security import security_configuration_errors
from app.db.session import get_db_session


logging.getLogger("uvicorn.access").disabled = True

app = FastAPI(
    title=settings.app_name,
    version="0.9.0",
    description=(
        "API experimental para triagem de lesões orais. "
        "Não fornece diagnóstico e não substitui avaliação profissional ou anatomopatológica."
    ),
)
app.add_middleware(SafeRequestLoggingMiddleware)
cors_origins = [
    origin.strip()
    for origin in settings.cors_allowed_origins.split(",")
    if origin.strip()
]
if "*" in cors_origins:
    raise RuntimeError("CORS_ALLOWED_ORIGINS cannot contain a wildcard.")
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}


@app.get("/ready")
def ready(session: Session = Depends(get_db_session)) -> dict[str, str]:
    configuration_errors = security_configuration_errors()
    if settings.app_env == "production" and not cors_origins:
        configuration_errors.append("CORS_ALLOWED_ORIGINS")
    if configuration_errors:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "invalid_settings": configuration_errors},
        )
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "dependency": "database"},
        ) from exc
    return {"status": "ready", "environment": settings.app_env}
