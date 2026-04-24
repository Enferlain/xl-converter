from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ConversionItemInput(BaseModel):
    path: str
    anchor_path: str | None = None


class ConversionRequest(BaseModel):
    items: list[ConversionItemInput]
    output_settings: dict[str, Any]
    modify_settings: dict[str, Any]
    app_settings: dict[str, Any]
    used_thread_count: int = Field(ge=1, default=1)


class ConversionException(BaseModel):
    code: str
    message: str
    path: str


class ConversionJobStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed", "canceled", "rejected"]
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    progress_current: int = 0
    progress_total: int = 0
    progress_line1: str = ""
    progress_line2: str = ""
    exceptions: list[ConversionException] = Field(default_factory=list)
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class UpdateStatusResponse(BaseModel):
    current_version: str
    latest_version: str
    update_available: bool
    download_url: str = ""
    message: str = ""
    message_url: str = ""
