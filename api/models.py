"""Pydantic models for API request/response."""

from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    task: str = Field(..., min_length=1, max_length=2000, description="研究课题")


class ResearchResponse(BaseModel):
    id: int
    task: str
    status: str
    report: str | None = None
    subtasks: str | None = None
    research_data: str | None = None
    critique: str | None = None
    draft: str | None = None
    created_at: str | None = None


class TaskListResponse(BaseModel):
    tasks: list[ResearchResponse]


class AppConfig(BaseModel):
    model: str = Field("qwen3.6-plus", min_length=1, max_length=100)
    llm_base_url: str = Field("https://dashscope.aliyuncs.com/compatible-mode/v1")
    temperature: float = Field(0, ge=0, le=2)
    search_enabled: bool = True
    tavily_topic: str = Field("news", pattern="^(general|news)$")
    tavily_max_results: int = Field(5, ge=1, le=20)
    tavily_search_depth: str = Field("advanced", pattern="^(basic|advanced)$")
    researcher_count: int = Field(3, ge=1, le=8)
    agent_timeout: int = Field(900, ge=60, le=3600)
    max_search_rounds: int = Field(3, ge=1, le=5)
