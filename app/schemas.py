from datetime import datetime

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    filename: str
    page_count: int
    file_size: int
    summary: str
    status: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class DocumentDetailResponse(DocumentResponse):
    error_message: str | None = None


class ErrorResponse(BaseModel):
    detail: str
