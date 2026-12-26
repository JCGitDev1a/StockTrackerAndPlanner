from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, field_validator

from app.core.finance import normalize_dividend_frequency


class SecurityCreateRequest(BaseModel):
    symbol: str
    company: str
    dividend_frequency: str | None = None

    @field_validator("dividend_frequency")
    @classmethod
    def check_dividend_frequency(cls, value: str | None) -> str | None:
        return None if value is None else normalize_dividend_frequency(value)


class SecurityUpdateRequest(BaseModel):
    dividend_frequency: str

    @field_validator("dividend_frequency")
    @classmethod
    def check_dividend_frequency(cls, value: str) -> str:
        return normalize_dividend_frequency(value)


class SecurityResponse(BaseModel):
    id: UUID
    symbol: str
    company: str
    dividend_frequency: str | None
    is_active: bool
    created_at: datetime

    model_config = {
        "from_attributes": True
    }
