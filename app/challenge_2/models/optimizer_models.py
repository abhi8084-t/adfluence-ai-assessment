"""
challenge_2/models/optimizer_models.py
Pydantic models for the campaign optimizer.
"""
from pydantic import BaseModel, Field, field_validator


class Creator(BaseModel):
    id: str = Field(..., description="Unique creator ID e.g. CR-01")
    name: str
    reach: int = Field(..., gt=0)
    cost: float = Field(..., gt=0)
    topics: list[str] = Field(..., min_length=1)
    conflict_ids: list[str] = Field(default_factory=list)


class OptimizeRequest(BaseModel):
    creators: list[Creator] | None = Field(default=None)
    target_topics: list[str] = Field(..., min_length=1)
    max_budget: float = Field(..., gt=0)

    @field_validator("creators")
    @classmethod
    def unique_creator_ids(cls, v: list[Creator] | None) -> list[Creator] | None:
        if v is None:
            return v

        if not v:
            raise ValueError("At least one creator is required when creators are provided.")

        ids = [c.id for c in v]
        if len(ids) != len(set(ids)):
            raise ValueError("All creator IDs must be unique.")
        return v


class CohortResult(BaseModel):
    selected_creator_ids: list[str]
    total_actual_cost: float
    optimized_synergy_score: float
