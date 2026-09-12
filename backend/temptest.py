from app.services.ai_quota import (
    mark_model_quota_exhausted,
    is_model_quota_exhausted,
    clear_model_quota_status,
)

# model = "gemini-3.6-flash"

# print(is_model_quota_exhausted(model))

# mark_model_quota_exhausted(model)

# print(is_model_quota_exhausted(model))

# clear_model_quota_status(model)

# print(is_model_quota_exhausted(model))

from app.services.ai_quota import mark_model_quota_exhausted

mark_model_quota_exhausted("gemini-3.6-flash")
mark_model_quota_exhausted("gemini-3.7-flash")

print("Quota markers created.")