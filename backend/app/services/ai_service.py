import logging
import time

from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.services.ai_config import (
    AI_MAX_ATTEMPTS_PER_MODEL,
    AI_RETRY_DELAY_SECONDS,
    GEMINI_API_KEY,
    GEMINI_MODELS,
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
    429,  # Too Many Requests
    500,  # Internal Server Error
    502,  # Bad Gateway
    503,  # Service Unavailable
    504,  # Gateway Timeout
}


def is_retryable_error(exc: Exception) -> bool:
    """
    Determine whether an AI provider error should trigger
    a retry or fallback attempt.
    """

    if isinstance(exc, APIError):

        status_code = getattr(
            exc,
            "code",
            None,
        )

        if status_code in RETRYABLE_STATUS_CODES:
            return True

    return False


def generate_content(
    *,
    prompt: str,
    system_instruction: str,
    response_mime_type: str = "application/json",
):
    """
    Generate content using Gemini with retry and model fallback.

    The configured models are attempted in priority order.

    Each model receives a limited number of attempts before
    the next fallback model is tried.
    """

    errors = []

    for model_name in GEMINI_MODELS:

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

                error_message = (
                    f"{model_name} "
                    f"(attempt {attempt}/"
                    f"{AI_MAX_ATTEMPTS_PER_MODEL}): "
                    f"{type(exc).__name__}: {exc}"
                )

                logger.warning(
                    error_message
                )

                errors.append(
                    error_message
                )

                # Non-retryable errors should immediately
                # move to the next model.
                if not is_retryable_error(exc):

                    logger.warning(
                        "Non-retryable error from %s. "
                        "Trying next fallback model.",
                        model_name,
                    )

                    break

                # Wait before retrying the same model.
                if attempt < AI_MAX_ATTEMPTS_PER_MODEL:

                    logger.info(
                        "Waiting %s seconds before retrying %s.",
                        AI_RETRY_DELAY_SECONDS,
                        model_name,
                    )

                    time.sleep(
                        AI_RETRY_DELAY_SECONDS
                    )

        logger.warning(
            "Model unavailable or failed: %s. "
            "Moving to next fallback model.",
            model_name,
        )

    raise AIServiceError(
        "All configured AI models failed.\n"
        + "\n".join(errors)
    )