from pydantic import BaseModel, Field


class CandidateCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)


class CandidateResponse(BaseModel):
    id: int
    full_name: str

    model_config = {
        "from_attributes": True,
    }