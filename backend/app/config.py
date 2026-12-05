import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root or backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _csv(name: str, default: str) -> list:
    return [x.strip() for x in _env(name, default).split(",") if x.strip()]


class Settings:
    PROJECT_NAME: str = "Context-Scoped Email Composer"
    VERSION: str = "2.0.0"
    API_PREFIX: str = "/api"

    # ---- environment / security
    APP_ENV: str = _env("APP_ENV", "development")           # development | production
    API_TOKEN: str = _env("API_TOKEN")                        # required when APP_ENV=production
    CORS_ORIGINS: list = _csv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,https://mail.google.com")

    # ---- generation
    GENERATOR: str = _env("GENERATOR", "auto")                # auto | gemini | openai_compat | template
    GEMINI_API_KEY: str = _env("GEMINI_API_KEY")
    GEMINI_MODEL: str = _env("GEMINI_MODEL", "gemini-2.5-flash")
    OPENAI_BASE_URL: str = _env("OPENAI_BASE_URL")            # e.g. http://localhost:11434/v1 (Ollama)
    OPENAI_MODEL: str = _env("OPENAI_MODEL", "llama3.1:8b")
    OPENAI_API_KEY: str = _env("OPENAI_API_KEY")
    GEN_TEMPERATURE: float = float(_env("GEN_TEMPERATURE", "0.3"))
    GEN_SEED: int = int(_env("GEN_SEED", "42"))
    GEN_TIMEOUT_S: float = float(_env("GEN_TIMEOUT_S", "30"))
    GEN_MAX_ATTEMPTS: int = int(_env("GEN_MAX_ATTEMPTS", "3"))
    GEN_BACKOFF_S: float = float(_env("GEN_BACKOFF_S", "1.0"))

    # ---- NLP / retrieval / verification
    NLP_BACKEND: str = _env("NLP_BACKEND", "rules")           # rules | llm
    TIMEZONE: str = _env("TIMEZONE", "")                      # IANA name; blank = server local time
    EMBEDDING_MODEL: str = _env("EMBEDDING_MODEL")            # enables the dense ranker (sentence-transformers)
    DENSE_MIN_SIM: float = float(_env("DENSE_MIN_SIM", "0.30"))
    NLI_MODEL: str = _env("NLI_MODEL")                        # enables NLI verification (transformers)
    EVIDENCE_TOP_K: int = int(_env("EVIDENCE_TOP_K", "5"))
    RANKING_CONFIG: Path = Path(_env("RANKING_CONFIG", str(BASE_DIR / "backend" / "ranking_config.json")))

    # ---- storage / privacy
    DB_PATH: Path = Path(_env("DB_PATH", str(BASE_DIR / "backend" / "email_composer.db")))
    DATABASE_URL: str = _env("DATABASE_URL", f"sqlite:///{DB_PATH}")
    RETENTION_DAYS: int = int(_env("RETENTION_DAYS", "30"))   # composition history older than this is deleted
    RESULTS_DIR: Path = Path(_env("RESULTS_DIR", str(BASE_DIR / "backend" / "eval_results")))

    def has_gemini_key(self) -> bool:
        k = self.GEMINI_API_KEY
        return bool(k) and len(k) > 5 and k != "your_gemini_api_key_here"

    def validate(self):
        if self.APP_ENV == "production":
            if not self.API_TOKEN:
                raise RuntimeError("API_TOKEN must be set when APP_ENV=production")
            if "*" in self.CORS_ORIGINS:
                raise RuntimeError("CORS_ORIGINS must not contain '*' in production")
        if self.NLP_BACKEND not in ("rules", "llm"):
            raise RuntimeError(f"NLP_BACKEND must be 'rules' or 'llm', got {self.NLP_BACKEND!r}")


settings = Settings()
