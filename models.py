"""
Data models for KURDOST
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
import time


class ProviderStatus(str, Enum):
    ACTIVE = "active"
    LIMITED = "limited"       # rate-limited but still usable
    COOLDOWN = "cooldown"     # temporarily paused after repeated failures
    INACTIVE = "inactive"


class Provider(BaseModel):
    id: str                            # e.g. "groq", "sambanova"
    name: str
    base_url: str
    api_key: str
    models: List[str] = []
    priority: int = 1                  # lower = higher priority
    weight: float = 1.0               # for weighted load balancing
    status: ProviderStatus = ProviderStatus.ACTIVE
    daily_quota: Optional[int] = None  # max requests per day; None = unlimited
    requests_today: int = 0
    failures: int = 0
    last_failure: float = 0.0
    last_success: float = 0.0
    avg_latency_ms: float = 0.0
    total_requests: int = 0
    cooldown_until: float = 0.0        # epoch seconds


class ProviderCreate(BaseModel):
    id: str
    name: str
    base_url: str
    api_key: str
    models: List[str] = []
    priority: int = 1
    weight: float = 1.0
    daily_quota: Optional[int] = None


class ProviderUpdate(BaseModel):
    api_key: Optional[str] = None
    priority: Optional[int] = None
    weight: Optional[float] = None
    daily_quota: Optional[int] = None
    status: Optional[ProviderStatus] = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1024
    provider_hint: Optional[str] = None   # prefer a specific provider
    strategy: Optional[str] = "smart"     # smart | round_robin | lowest_latency | priority


class RoutingStrategy(str, Enum):
    SMART = "smart"
    ROUND_ROBIN = "round_robin"
    LOWEST_LATENCY = "lowest_latency"
    PRIORITY = "priority"


class UsageRecord(BaseModel):
    provider_id: str
    model: str
    tokens_used: int = 0
    latency_ms: float = 0.0
    success: bool = True
    timestamp: float = Field(default_factory=time.time)
    error: Optional[str] = None
