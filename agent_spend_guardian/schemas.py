from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    organization_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    email: str
    organization_id: int
    subscription_tier: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class AgentCostCreate(BaseModel):
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    tags: Optional[List[str]] = None


class AgentCostResponse(BaseModel):
    id: int
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    tags: Optional[List[str]]
    timestamp: datetime
    
    class Config:
        from_attributes = True


class BudgetCreate(BaseModel):
    period: str  # daily, weekly, monthly
    amount_usd: float
    alert_threshold: float = 0.8
    webhook_url: Optional[str] = None


class BudgetResponse(BaseModel):
    id: int
    period: str
    amount_usd: float
    alert_threshold: float
    webhook_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class CostSummary(BaseModel):
    total_cost: float
    total_calls: int
    by_provider: dict
    by_model: dict
    by_tag: dict
