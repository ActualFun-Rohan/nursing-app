from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Supabase
    SUPABASE_URL: str
    SUPABASE_SERVICE_ROLE_KEY: str
    SUPABASE_JWT_SECRET: str

    @property
    def normalized_supabase_url(self) -> str:
        return self.SUPABASE_URL.strip().strip('"').strip("'").rstrip("/")

    @property
    def normalized_service_role_key(self) -> str:
        return self.SUPABASE_SERVICE_ROLE_KEY.strip().strip('"').strip("'")

    # Google Gemini
    GEMINI_API_KEY: str
    GEMINI_MODEL_SYNTH: str = "gemini-1.5-flash"
    GEMINI_MODEL_OCR: str = "gemini-1.5-flash"
    GEMINI_EMBED_MODEL: str = "text-embedding-004"
    EMBED_DIM: int = 768

    # Processing
    QUOTE_MATCH_THRESHOLD: int = 92
    MAX_PDF_MB: int = 50
    MAX_PAGES: int = 250
    DAILY_TOKEN_BUDGET_PER_USER: int = 500000
    RETRIEVAL_MIN_SCORE: float = 0.3
    SYNTH_PAGES_PER_CALL: int = 8

    # Web
    WEB_ORIGIN: str = ""

    # Worker
    WORKER_PORT: int = 8000
    POLL_INTERVAL_SECONDS: int = 5
    MAX_JOB_ATTEMPTS: int = 3

    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()