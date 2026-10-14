from pydantic import BaseModel

from app.models.resume_flag import ResumeFlagStatus


class ResumeFlagStatusUpdate(BaseModel):
    status: ResumeFlagStatus