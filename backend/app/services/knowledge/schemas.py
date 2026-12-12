from pydantic import BaseModel, Field


class RetrievedChunkItem(BaseModel):
    chunk_id: str
    source_id: str
    source_title: str
    source_type: str
    source_version: int
    validity_status: str
    created_at: str
    section_title: str | None = None
    content: str
    similarity: float


class RAGAnswerOutput(BaseModel):
    answer: str = Field(..., min_length=1)
    retrieved_sources: list[str] = Field(default_factory=list)
    supporting_evidence: list[str] = Field(default_factory=list)
    source_versions: list[str] = Field(default_factory=list)
    source_timestamps: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    unsupported_claims: list[str] = Field(default_factory=list)
    conflicting_information: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
