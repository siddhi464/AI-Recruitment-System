import redis

from app.services.ai_config import GEMINI_MODELS


REDIS_URL = "redis://localhost:6379/0"
QUOTA_COOLDOWN_SECONDS = 60 * 60 * 24


redis_client = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
)


def _quota_key(model_name: str) -> str:
    return f"ai:gemini:quota_exhausted:{model_name}"


def is_model_quota_exhausted(model_name: str) -> bool:
    """
    Check whether a model is currently marked as having
    exhausted its quota.
    """
    return redis_client.exists(
        _quota_key(model_name)
    ) == 1


def mark_model_quota_exhausted(model_name: str) -> None:
    """
    Mark a model as quota-exhausted.

    The key automatically expires after the configured
    cooldown period.
    """
    redis_client.set(
        _quota_key(model_name),
        "1",
        ex=QUOTA_COOLDOWN_SECONDS,
    )


def clear_model_quota_status(model_name: str) -> None:
    """
    Remove the quota-exhausted marker for a model.
    """
    redis_client.delete(
        _quota_key(model_name)
    )


def get_available_models() -> list[str]:
    """
    Return Gemini models that are not currently marked
    as quota-exhausted.
    """
    return [
        model_name
        for model_name in GEMINI_MODELS
        if not is_model_quota_exhausted(model_name)
    ]
