import logging
import random
import time

from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.services.ai_config import (
    AI_MAX_ATTEMPTS_PER_MODEL,
    AI_RETRY_DELAY_SECONDS,
    AI_MAX_RETRY_DELAY_SECONDS,
    AI_RETRY_JITTER_SECONDS,
    GEMINI_API_KEY,
    GEMINI_MODELS,
)

from app.services.ai_quota import (
    is_model_quota_exhausted,
    mark_model_quota_exhausted,
    clear_model_quota_status,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# Gemini Client
# ---------------------------------------------------------

client = genai.Client(
    api_key=GEMINI_API_KEY
)


# ---------------------------------------------------------
# Custom Exception
# ---------------------------------------------------------

class AIServiceError(Exception):
    """
    Raised when all configured AI models fail.
    """

    pass


# ---------------------------------------------------------
# Retryable Status Codes
# ---------------------------------------------------------

RETRYABLE_STATUS_CODES = {
    429,  # Rate limit / quota
    500,  # Internal Server Error
    502,  # Bad Gateway
    503,  # Service Unavailable
    504,  # Gateway Timeout
}


# ---------------------------------------------------------
# Error Classification
# ---------------------------------------------------------

def get_status_code(exc: Exception) -> int | None:
    """
    Extract the HTTP status code from a Gemini API error.
    """

    if isinstance(exc, APIError):
        return getattr(
            exc,
            "code",
            None,
        )

    return None


def is_quota_exhausted_error(exc: Exception) -> bool:
    """
    Determine whether a 429 error is caused by exhausted
    quota rather than a temporary rate limit.

    Gemini quota errors commonly contain terms such as:

    - RESOURCE_EXHAUSTED
    - quota exceeded
    - quota
    - daily
    - limit
    """

    status_code = get_status_code(exc)

    if status_code != 429:
        return False

    error_text = str(exc).lower()

    quota_indicators = (
        "resource_exhausted",
        "quota exceeded",
        "quota",
        "daily",
        "limit",
    )

    return any(
        indicator in error_text
        for indicator in quota_indicators
    )


def is_retryable_error(exc: Exception) -> bool:
    """
    Determine whether an AI provider error is temporary
    and should be retried.

    Important:
    A 429 caused by exhausted quota is NOT retried.
    The next configured model is tried instead.
    """

    status_code = get_status_code(exc)

    if status_code is None:
        return False

    # -----------------------------------------------------
    # Quota exhausted
    # -----------------------------------------------------

    if is_quota_exhausted_error(exc):
        return False

    # -----------------------------------------------------
    # Other retryable provider errors
    # -----------------------------------------------------

    return status_code in RETRYABLE_STATUS_CODES


# ---------------------------------------------------------
# Backoff
# ---------------------------------------------------------

def calculate_retry_delay(attempt: int) -> float:
    """
    Calculate exponential backoff with jitter.

    Example with a base delay of 2 seconds:

        attempt 1 -> approximately 2 seconds
        attempt 2 -> approximately 4 seconds
        attempt 3 -> approximately 8 seconds

    The delay is capped to avoid excessively long waits.
    """

    exponential_delay = (
        AI_RETRY_DELAY_SECONDS
        * (2 ** (attempt - 1))
    )

    capped_delay = min(
        exponential_delay,
        AI_MAX_RETRY_DELAY_SECONDS,
    )

    jitter = random.uniform(
        0,
        AI_RETRY_JITTER_SECONDS,
    )

    return capped_delay + jitter


# ---------------------------------------------------------
# AI Generation
# ---------------------------------------------------------

def generate_content(
    *,
    prompt: str,
    system_instruction: str,
    response_mime_type: str = "application/json",
):
    """
    Generate content using Gemini with:

    1. Quota-aware 429 handling
    2. Retryable-error detection
    3. Exponential backoff
    4. Jitter
    5. Model fallback
    6. Permanent-error detection

    Models are attempted in the order defined by GEMINI_MODELS.
    """

    errors = []

    for model_name in GEMINI_MODELS:
        # ---------------------------------------------------------
        # Quota protection
        # ---------------------------------------------------------

        if is_model_quota_exhausted(model_name):
            logger.info(
                "Skipping %s because its quota is currently "
                "marked as exhausted.",
                model_name,
            )
            continue

        logger.info(
            "Attempting AI model: %s",
            model_name,
        )

        for attempt in range(
            1,
            AI_MAX_ATTEMPTS_PER_MODEL + 1,
        ):

            try:

                logger.info(
                    "AI model %s - attempt %s/%s",
                    model_name,
                    attempt,
                    AI_MAX_ATTEMPTS_PER_MODEL,
                )

                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type=response_mime_type,
                    ),
                )

                if not response.text:
                    raise ValueError(
                        f"Model {model_name} "
                        "returned an empty response."
                    )

                logger.info(
                    "AI model succeeded: %s",
                    model_name,
                )

                return response

            except Exception as exc:

                status_code = get_status_code(exc)

                error_message = (
                    f"{model_name} "
                    f"(attempt {attempt}/"
                    f"{AI_MAX_ATTEMPTS_PER_MODEL}): "
                    f"{type(exc).__name__}: {exc}"
                )

                errors.append(error_message)

                # -------------------------------------------------
                # Quota exhausted
                # -------------------------------------------------

                if is_quota_exhausted_error(exc):

                    logger.warning(
                        "Quota exhausted for %s. "
                        "Skipping retry and moving to next model.",
                        model_name,
                    )

                    break

                # -------------------------------------------------
                # Non-retryable error
                # -------------------------------------------------

                if not is_retryable_error(exc):

                    logger.warning(
                        "Non-retryable error from %s "
                        "(status=%s): %s",
                        model_name,
                        status_code,
                        exc,
                    )

                    break

                # -------------------------------------------------
                # Retryable transient error
                # -------------------------------------------------

                logger.warning(
                    "Retryable error from %s "
                    "(status=%s): %s",
                    model_name,
                    status_code,
                    exc,
                )

                if attempt >= AI_MAX_ATTEMPTS_PER_MODEL:

                    logger.warning(
                        "Maximum attempts reached for %s.",
                        model_name,
                    )

                    break

                retry_delay = calculate_retry_delay(
                    attempt
                )

                logger.info(
                    "Retrying %s in %.2f seconds.",
                    model_name,
                    retry_delay,
                )

                time.sleep(retry_delay)

        logger.warning(
            "Model %s failed or became unavailable. "
            "Trying next configured model.",
            model_name,
        )

    # ---------------------------------------------------------
    # All models failed
    # ---------------------------------------------------------

    raise AIServiceError(
        "All configured AI models failed.\n"
        + "\n".join(errors)
    )