from pydantic import BaseModel, Field, field_validator


class StartRequest(BaseModel):
    text: str = Field(..., min_length=1)

    @field_validator("text")
    @classmethod
    def require_non_blank_text(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("text must not be blank")
        return value


class StartResponse(BaseModel):
    tracking_id: str


class AuditResponse(BaseModel):
    tracking_id: str
    suggestions: list[str]
    needs_polish: bool


class FinalizeResponse(BaseModel):
    tracking_id: str
    final_text: str
    iteration_count: int
    summary: str

