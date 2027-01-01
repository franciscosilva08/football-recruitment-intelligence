"""Validated contracts for the local recruitment service."""

from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Group = Literal["MID", "DEF", "FWD"]
CohortMinimum = Literal[600, 900, 1200]
Age = Annotated[int, Field(ge=14, le=60)]
Minutes = Annotated[int, Field(ge=0, le=4000)]
Score = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
Weight = Annotated[float, Field(ge=0, le=1000000, allow_inf_nan=False)]
Spell = Annotated[str, Field(min_length=1, max_length=80)]
Name = Annotated[str, Field(min_length=1, max_length=100)]
ClubIDs = Annotated[list[int], Field(max_length=20)]
ScopeIDs = Annotated[list[Annotated[str, Field(pattern=r"^[a-z0-9-]{1,48}$")]], Field(max_length=24)]
Normalisation = Literal["within_competition", "pooled"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class MetricWeight(Contract):
    feature: Name
    weight: Weight


class Scenario(Contract):
    reference_id: Spell
    candidate_scopes: ScopeIDs = Field(default_factory=list)
    normalisation: Normalisation = "within_competition"
    peer_id: Spell | None = None
    cohort_minimum: CohortMinimum = 900
    min_age: Age = 16
    max_age: Age = 23
    min_minutes: Minutes = 900
    min_score: Score = 0
    exclude_reference_club: bool = True
    club_ids: ClubIDs = Field(default_factory=list)
    top_k: Annotated[int, Field(ge=1, le=50)] = 10
    strategy: Name = "Position default"
    weights: Annotated[list[MetricWeight], Field(max_length=8)] | None = None

    @model_validator(mode="after")
    def valid_filters(self):
        if self.min_age > self.max_age:
            raise ValueError("Minimum age cannot exceed maximum age")
        if len(set(self.club_ids)) != len(self.club_ids):
            raise ValueError("Duplicate club IDs")
        if len(set(self.candidate_scopes)) != len(self.candidate_scopes):
            raise ValueError("Duplicate competition-season filters")
        if (self.strategy == "Custom") != (self.weights is not None):
            raise ValueError(
                "Custom strategy requires weights; presets use their documented weights"
            )
        return self


class ScenarioPatch(Contract):
    reference_id: Spell | None = None
    candidate_scopes: ScopeIDs | None = None
    normalisation: Normalisation | None = None
    peer_id: Spell | None = None
    cohort_minimum: CohortMinimum | None = None
    min_age: Age | None = None
    max_age: Age | None = None
    min_minutes: Minutes | None = None
    min_score: Score | None = None
    exclude_reference_club: bool | None = None
    club_ids: ClubIDs | None = None
    top_k: Annotated[int, Field(ge=1, le=50)] | None = None
    strategy: Name | None = None
    weights: Annotated[list[MetricWeight], Field(max_length=8)] | None = None


class GroupAdjustment(Contract):
    group: Literal[
        "Defensive contribution",
        "Progression",
        "Chance creation",
        "Passing and distribution",
        "Goal threat",
    ]
    factor: Annotated[float, Field(gt=0, le=10, allow_inf_nan=False)]


class Settings(Contract):
    provider: Literal["standard", "mock", "ollama", "openai"] = "standard"
    model: Annotated[str, Field(max_length=100)] = ""
    ollama_url: Annotated[str, Field(max_length=100)] = "http://127.0.0.1:11434"


class AssistantRequest(Contract):
    message: Annotated[str, Field(min_length=1, max_length=1500)]
    read_only: bool = False
    view: Literal["assistant", "recruitment", "comparison", "simulation"] | None = None


class ProposalDecision(Contract):
    proposal_id: Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]
    apply: bool


class ReportRequest(Contract):
    objective: Annotated[str, Field(min_length=1, max_length=300)] = (
        "Historical recruitment screening"
    )
    count: Annotated[int, Field(ge=1, le=5)] = 3
