from functools import lru_cache

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RAJ PCM AI CLASSES"
    institute_name: str = "RAJ PCM AI CLASSES"
    environment: str = "local"
    secret_key: str = "change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    database_url: str = "sqlite:///./lms_local.db"
    redis_url: str = "redis://localhost:6379/0"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "lms-assets"
    backend_cors_origins: list[AnyHttpUrl | str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://127.0.0.1:3000"]
    # Set payment_provider=phonepe and provide the sandbox credentials below for PhonePe test checkout.
    payment_provider: str = "mock"
    phonepe_base_url: str = "https://api-preprod.phonepe.com"
    phonepe_oauth_endpoint: str = "/apis/pg-sandbox/v1/oauth/token"
    phonepe_oauth_fallback_endpoint: str = "/apis/identity-manager/v1/oauth/token"
    phonepe_pay_endpoint: str = "/apis/pg-sandbox/checkout/v2/pay"
    phonepe_status_endpoint_template: str = "/apis/pg-sandbox/checkout/v2/order/{merchant_order_id}/status"
    phonepe_client_id: str = ""
    phonepe_client_secret: str = ""
    phonepe_client_version: str = "1"
    phonepe_allow_mock_on_sandbox_failure: bool = True
    phonepe_redirect_base_url: str = "http://localhost:3000"
    phonepe_merchant_id: str = ""
    phonepe_salt_key: str = ""
    phonepe_salt_index: str = "1"
    phonepe_redirect_url: str = "http://localhost:3000/app/payments"
    phonepe_callback_url: str = "http://localhost:8000/api/v1/payments/phonepe/callback"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def assemble_cors(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str) and not value.startswith("["):
            return [item.strip() for item in value.split(",")]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
