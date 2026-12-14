from typing import Annotated, Literal

from pydantic import BaseModel, Field

type Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9._-]{1,100}$")]


class Observation(BaseModel):
    id: Identifier
    availability: Literal["unknown", "available", "full", "offline"] = "unknown"
    free_slots: int | None = Field(default=None, ge=0, le=1024)
    checked_at: str | None = None
    capacity: float | None = Field(default=None, ge=0, le=1)
    quality: float | None = Field(default=None, ge=0, le=1)
