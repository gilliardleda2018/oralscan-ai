from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "OralScan AI")
    app_env: str = os.getenv("APP_ENV", "development")
    max_image_mb: int = int(os.getenv("MAX_IMAGE_MB", "8"))
    min_image_width: int = int(os.getenv("MIN_IMAGE_WIDTH", "640"))
    min_image_height: int = int(os.getenv("MIN_IMAGE_HEIGHT", "480"))
    min_laplacian_variance: float = float(
        os.getenv("MIN_LAPLACIAN_VARIANCE", "100.0")
    )
    min_mean_brightness: float = float(os.getenv("MIN_MEAN_BRIGHTNESS", "40.0"))
    max_mean_brightness: float = float(os.getenv("MAX_MEAN_BRIGHTNESS", "215.0"))
    max_saturated_pixel_ratio: float = float(
        os.getenv("MAX_SATURATED_PIXEL_RATIO", "0.15")
    )
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://oralscan:oralscan@localhost:5432/oralscan",
    )
    image_storage_base_uri: str = os.getenv(
        "IMAGE_STORAGE_BASE_URI", "private://oralscan"
    ).rstrip("/")
    fusion_artifact_path: str | None = os.getenv("FUSION_ARTIFACT_PATH") or None
    jwt_secret: str = os.getenv("JWT_SECRET", "")
    jwt_issuer: str = os.getenv("JWT_ISSUER", "oralscan-ai")
    jwt_audience: str = os.getenv("JWT_AUDIENCE", "oralscan-research")
    jwt_access_token_minutes: int = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30"))
    auth_users_json: str = os.getenv("AUTH_USERS_JSON", "{}")
    rate_limit_requests: int = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
    rate_limit_window_seconds: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    private_storage_root: str = os.getenv("PRIVATE_STORAGE_ROOT", "data/private")
    image_storage_backend: str = os.getenv("IMAGE_STORAGE_BACKEND", "local")
    gcs_bucket_name: str = os.getenv("GCS_BUCKET_NAME", "")
    storage_signing_secret: str = os.getenv("STORAGE_SIGNING_SECRET", "")
    signed_url_ttl_seconds: int = int(os.getenv("SIGNED_URL_TTL_SECONDS", "300"))
    retention_days: int = int(os.getenv("RETENTION_DAYS", "365"))
    cors_allowed_origins: str = os.getenv("CORS_ALLOWED_ORIGINS", "")


settings = Settings()
