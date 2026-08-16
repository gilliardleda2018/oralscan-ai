import json
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db_session
from app.core.model_factory import create_fusion_model
from app.core.rate_limit import enforce_rate_limit, rate_limiter
from app.core.security import (
    AuthenticatedUser,
    Role,
    authenticate_user,
    create_access_token,
    require_roles,
)
from app.db.models import ImageRecord
from app.schemas.cases import CaseAuditResponse, PriorityQueueResponse
from app.schemas.clinical import TriagePayload
from app.schemas.triage import TriageResponse
from app.services.case_service import CaseService
from app.services.image_quality import assess_image_quality
from app.services.private_storage import private_image_storage
from app.services.retention import RetentionService
from app.services.triage_service import TriageService

router = APIRouter(prefix="/api/v1", tags=["triage"])
service = TriageService(fusion_model=create_fusion_model())
case_service = CaseService()
retention_service = RetentionService()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    role: Role


class SignedUrlResponse(BaseModel):
    url: str
    expires_in: int


class RetentionResponse(BaseModel):
    cutoff: str
    matched_cases: int
    deleted_cases: int
    deleted_images: int
    storage_errors: int
    dry_run: bool


@router.get("/specialist/queue", response_model=PriorityQueueResponse)
def specialist_queue(
    request: Request,
    response: Response,
    offset: int = 0,
    limit: int = 25,
    category: str | None = None,
    session: Session = Depends(get_db_session),
    user: AuthenticatedUser = Depends(require_roles(Role.SPECIALIST)),
) -> PriorityQueueResponse:
    if offset < 0 or limit < 1 or limit > 100:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    allowed_categories = {
        "avaliacao_prioritaria",
        "inconclusivo",
        "baixa_suspeicao",
    }
    if category is not None and category not in allowed_categories:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    enforce_rate_limit(request=request, response=response, user=user)
    return case_service.get_priority_queue(
        session, offset=offset, limit=limit, category=category
    )


@router.post("/auth/token", response_model=TokenResponse, tags=["auth"])
def issue_token(
    request: Request,
    response: Response,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> TokenResponse:
    client_host = request.client.host if request.client else "unknown"
    result = rate_limiter.check(f"auth:{client_host}")
    response.headers["X-RateLimit-Limit"] = str(result.limit)
    response.headers["X-RateLimit-Remaining"] = str(result.remaining)
    user = authenticate_user(form.username, form.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(
        access_token=create_access_token(user),
        expires_in=settings.jwt_access_token_minutes * 60,
        role=user.role,
    )


@router.post("/triage", response_model=TriageResponse)
async def triage(
    request: Request,
    response: Response,
    payload: str = Form(...),
    image: UploadFile = File(...),
    pseudonymous_patient_id: UUID | None = Form(default=None),
    consent_version: str = Form(default="research-mvp-1", min_length=1, max_length=64),
    session: Session = Depends(get_db_session),
    user: AuthenticatedUser = Depends(require_roles(Role.COLLECTOR)),
) -> TriageResponse:
    enforce_rate_limit(response=response, request=request, user=user)
    try:
        clinical_payload = TriagePayload.model_validate(json.loads(payload))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Payload clínico inválido: {exc}",
        ) from exc

    content = await image.read()
    quality = assess_image_quality(content, image.content_type)
    result = service.run(clinical_payload, content, quality)
    try:
        case_id, prediction_id = case_service.persist_triage(
            session,
            payload=clinical_payload,
            image_content=content,
            image_content_type=image.content_type,
            quality=quality,
            result=result,
            pseudonymous_patient_id=pseudonymous_patient_id or uuid4(),
            consent_version=consent_version,
        )
    except (OSError, SQLAlchemyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível registrar a triagem com segurança.",
        ) from exc

    return result.model_copy(update={"case_id": case_id, "prediction_id": prediction_id})


@router.get("/cases/{case_id}", response_model=CaseAuditResponse)
def get_case(
    case_id: UUID,
    request: Request,
    response: Response,
    session: Session = Depends(get_db_session),
    user: AuthenticatedUser = Depends(
        require_roles(Role.SPECIALIST, Role.RESEARCHER)
    ),
) -> CaseAuditResponse:
    enforce_rate_limit(request=request, response=response, user=user)
    result = case_service.get_case(session, case_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Caso não encontrado.")
    return result


@router.post(
    "/cases/{case_id}/images/{image_id}/access-url",
    response_model=SignedUrlResponse,
)
def create_image_access_url(
    case_id: UUID,
    image_id: UUID,
    request: Request,
    response: Response,
    session: Session = Depends(get_db_session),
    user: AuthenticatedUser = Depends(
        require_roles(Role.SPECIALIST, Role.RESEARCHER)
    ),
) -> SignedUrlResponse:
    enforce_rate_limit(request=request, response=response, user=user)
    image = case_service.get_image(session, case_id, image_id)
    if image is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    token = private_image_storage.create_signed_token(image.private_uri, image.id)
    return SignedUrlResponse(
        url=f"/api/v1/private-images?token={token}",
        expires_in=settings.signed_url_ttl_seconds,
    )


@router.get("/private-images")
def read_private_image(
    token: str,
    request: Request,
    session: Session = Depends(get_db_session),
) -> Response:
    client_host = request.client.host if request.client else "unknown"
    rate_limiter.check(f"signed-image:{client_host}")
    image_id, private_uri = private_image_storage.verify_signed_token(token)
    image = session.get(ImageRecord, image_id)
    if image is None or image.private_uri != private_uri:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    try:
        content = private_image_storage.read(private_uri)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Armazenamento privado temporariamente indisponível.",
        ) from exc
    return Response(content=content, media_type=image.mime_type or "application/octet-stream")


@router.post("/admin/retention/purge", response_model=RetentionResponse)
def purge_retention(
    request: Request,
    response: Response,
    dry_run: bool = True,
    session: Session = Depends(get_db_session),
    user: AuthenticatedUser = Depends(require_roles(Role.ADMIN)),
) -> RetentionResponse:
    enforce_rate_limit(request=request, response=response, user=user)
    result = retention_service.purge(session, dry_run=dry_run)
    return RetentionResponse(
        cutoff=result.cutoff.isoformat(),
        matched_cases=result.matched_cases,
        deleted_cases=result.deleted_cases,
        deleted_images=result.deleted_images,
        storage_errors=result.storage_errors,
        dry_run=result.dry_run,
    )
