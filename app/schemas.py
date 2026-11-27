from datetime import datetime
from pydantic import BaseModel, Field

class MetricIn(BaseModel):
    service: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=80)
    value: float
    recorded_at: datetime | None = None

class MetricOut(BaseModel):
    id: int; service: str; name: str; value: float; recorded_at: datetime; incident_id: int | None
    model_config = {"from_attributes": True}

class IncidentOut(BaseModel):
    id: int; service: str; severity: str; status: str; summary: str; started_at: datetime; resolved_at: datetime | None
    model_config = {"from_attributes": True}

class EventOut(BaseModel):
    id: int; incident_id: int; event_type: str; message: str; details: dict; created_at: datetime
    model_config = {"from_attributes": True}

class LoginIn(BaseModel):
    username: str
    password: str
