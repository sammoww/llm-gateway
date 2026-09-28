import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings:
    # Upstream Provider Keys
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")

    # Server Configuration
    GATEWAY_HOST: str = os.getenv("GATEWAY_HOST", "0.0.0.0")
    GATEWAY_PORT: int = int(os.getenv("GATEWAY_PORT", "8000"))
    GATEWAY_API_KEY: str = os.getenv("GATEWAY_API_KEY", "gw-secret-key-12345")

    # Routing Defaults
    PRIMARY_MODEL: str = "gemini-3.5-flash"
    FALLBACK_MODEL: str = "llama-3.1-8b-instant"
    DEFAULT_TIMEOUT_SECONDS: float = 8.0

    # Response Caching Defaults
    CACHE_ENABLED: bool = os.getenv("CACHE_ENABLED", "true").lower() in ("true", "1", "yes")
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "3600"))
    CACHE_MAX_ENTRIES: int = int(os.getenv("CACHE_MAX_ENTRIES", "1000"))

settings = Settings()
