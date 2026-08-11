import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class CapabilityDefinition(BaseModel):
    id: str
    name: str
    description: str = ""
    version: str = "1.0"
    required_inputs: list[str] = Field(default_factory=list)
    expected_outputs: list[str] = Field(default_factory=list)


class CapabilityRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    capability: str
    input_artifacts: dict = Field(default_factory=dict)
    context: dict = Field(default_factory=dict)
    constraints: dict = Field(default_factory=dict)
    output_format: str = "json"


class CapabilityResponse(BaseModel):
    request_id: str
    capability: str
    structured_result: dict = Field(default_factory=dict)
    confidence: float = 0.0
    validation_status: str = "pending"
    traceability_refs: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProviderRequest(BaseModel):
    model: str = "gpt-4o-mini"
    messages: list[dict] = Field(default_factory=list)
    temperature: float = 0.0
    max_tokens: int = 2048
    response_format: str | None = None


class ProviderResponse(BaseModel):
    content: str = ""
    model: str = ""
    usage: dict = Field(default_factory=dict)
    finish_reason: str = ""
    success: bool = True
    error: str | None = None
