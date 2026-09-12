import os
from pathlib import Path

from dotenv import load_dotenv


# ---------------------------------------------------------
# Project / Backend Configuration
# ---------------------------------------------------------

# ai_config.py is located at:
# backend/app/services/ai_config.py
#
# parents[0] = services
# parents[1] = app
# parents[2] = backend

BASE_DIR = Path(__file__).resolve().parents[2]

ENV_FILE = BASE_DIR / ".env"


# ---------------------------------------------------------
# Load Environment Variables
# ---------------------------------------------------------

load_dotenv(
    dotenv_path=ENV_FILE
)


# ---------------------------------------------------------
# Gemini API Configuration
# ---------------------------------------------------------

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY"
)

if not GEMINI_API_KEY:
    raise RuntimeError(
        f"GEMINI_API_KEY is not configured. "
        f"Expected .env file at: {ENV_FILE}"
    )


# ---------------------------------------------------------
# Gemini Model Fallback Order
# ---------------------------------------------------------

GEMINI_MODELS = [
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.1-flash-lite",
]


# ---------------------------------------------------------
# Retry Configuration
# ---------------------------------------------------------

# Number of attempts for genuinely retryable transient errors.
AI_MAX_ATTEMPTS_PER_MODEL = 2

# Initial retry delay in seconds.
AI_RETRY_DELAY_SECONDS = 2

# Maximum delay between retries.
AI_MAX_RETRY_DELAY_SECONDS = 30

# Small random jitter prevents multiple workers from
# retrying at exactly the same time.
AI_RETRY_JITTER_SECONDS = 1

AI_MAX_CONCURRENT_TASKS = 1