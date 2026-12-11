"""Schemas for cloud cost estimation, breakdowns, and trend forecasting."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CostEstimateRequest(BaseModel):
    """Payload to request an infrastructure cost estimate."""

    description: str = Field(
        ..., min_length=3, description="Description of the workload or infrastructure"
    )
    resources: Optional[List[Dict[str, Any]]] = None


class CostItem(BaseModel):
    """Cost breakdown entry for a specific cloud service or component."""

    service: str
    resource_id: Optional[str] = None
    monthly_cost: float
    description: str


class CostEstimateResponse(BaseModel):
    """Comprehensive monthly and annual cost estimate."""

    total_monthly: float
    total_annual: float
    currency: str = "USD"
    items: List[CostItem] = Field(default_factory=list)
    disclaimer: str
    generated_at: datetime


class CostTrend(BaseModel):
    """Historical or projected cost for a specific month."""

    month: str
    amount: float
