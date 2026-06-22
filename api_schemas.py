"""
Additional Pydantic schemas for API requests/responses
"""

from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 1800  # 30 minutes


class LoginRequest(BaseModel):
    username: str
    password: str


class ProviderStatsResponse(BaseModel):
    id: int
    provider_id: str
    name: str
    status: str
    requests_today: int
    total_requests: int
    avg_latency_ms: float
    failures: int
    quota_used: str
    last_success: float
    last_failure: float


class UsageStatsResponse(BaseModel):
    total_requests: int
    successful: int
    failed: int
    success_rate: float
    avg_latency_ms: float
    providers: dict


class APIKeyResponse(BaseModel):
    id: int
    provider_id: str
    is_active: bool
    last_used: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    status: str
    active_providers: int
    total_providers: int
    database_connected: bool
