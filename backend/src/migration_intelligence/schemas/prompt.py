from datetime import datetime

from pydantic import BaseModel, Field


class PromptTemplate(BaseModel):
    id: str = ""
    name: str
    template: str
    variables: list[str] = Field(default_factory=list)
    version: str = "1.0"
    description: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RenderedPrompt(BaseModel):
    prompt_id: str
    content: str
    variables_used: dict = Field(default_factory=dict)
    missing_variables: list[str] = Field(default_factory=list)


class PromptVersion(BaseModel):
    version_id: str = ""
    prompt_id: str
    version: str
    template: str
    variables: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
