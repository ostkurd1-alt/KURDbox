"""
SQLAlchemy database models for KURDOST
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Enum as SQLEnum
from sqlalchemy.sql import func
from datetime import datetime
from database import Base
import enum as py_enum


class ProviderStatusEnum(str, py_enum.Enum):
    ACTIVE = "active"
    LIMITED = "limited"
    COOLDOWN = "cooldown"
    INACTIVE = "inactive"


class DBProvider(Base):
    """Database model for API providers"""
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(String, unique=True, index=True)  # e.g., "groq", "sambanova"
    name = Column(String)
    base_url = Column(String)
    api_key = Column(String)  # Will be encrypted in production
    models = Column(Text)  # JSON string of models
    priority = Column(Integer, default=1)
    weight = Column(Float, default=1.0)
    status = Column(SQLEnum(ProviderStatusEnum), default=ProviderStatusEnum.ACTIVE)
    daily_quota = Column(Integer, nullable=True)
    requests_today = Column(Integer, default=0)
    failures = Column(Integer, default=0)
    last_failure = Column(Float, default=0.0)
    last_success = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=0.0)
    total_requests = Column(Integer, default=0)
    cooldown_until = Column(Float, default=0.0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class DBUsageRecord(Base):
    """Database model for usage history"""
    __tablename__ = "usage_records"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(String, index=True)
    model = Column(String)
    tokens_used = Column(Integer, default=0)
    latency_ms = Column(Float, default=0.0)
    success = Column(Boolean, default=True)
    error = Column(Text, nullable=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True)


class DBUser(Base):
    """Database model for users (API key management)"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class DBAPIKey(Base):
    """Database model for stored API keys"""
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    provider_id = Column(String, index=True)
    encrypted_key = Column(Text)  # Fernet encrypted
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
