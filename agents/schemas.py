from pydantic import BaseModel, Field


class BrandRequirements(BaseModel):

    brand_name: str | None = None
    product: str | None = None
    campaign_goal: str | None = None

    niches: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=list)

    target_audience: str | None = None
    target_location: str | None = None

    min_followers: int | None = Field(default=None, ge=0)
    max_followers: int | None = Field(default=None, ge=0)
    min_engagement_rate: float | None = None

    budget: float | None = Field(default=None, ge=0)
    currency: str | None = None
    budget_type: str | None = None

    creator_count: int | None = Field(default=None, gt=0)

    deliverables: list[str] = Field(default_factory=list)
    additional_requirements: list[str] = Field(default_factory=list)