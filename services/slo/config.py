import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    OBSERVABILITY_SERVICE_URL = os.getenv("OBSERVABILITY_SERVICE_URL", "http://127.0.0.1:8001")
    CONTEXT_SERVICE_URL = os.getenv("CONTEXT_SERVICE_URL", "http://127.0.0.1:8002")
    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://sre_user:sre_password@postgres:5432/sre_db")
    
    DEFAULT_LATENCY_SLO_MS = float(os.getenv("DEFAULT_LATENCY_SLO_MS", "300.0"))
    DEFAULT_ERROR_RATE_SLO = float(os.getenv("DEFAULT_ERROR_RATE_SLO", "0.01"))
    
    ENV = os.getenv("ENV", "dev")

settings = Settings()
