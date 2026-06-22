"""
KURDOST API routes
"""

import time
import logging
import httpx
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import timedelta

from models import (
    Provider, ProviderCreate, ProviderUpdate,
    ChatRequest, UsageRecord, ProviderStatus
)
from api_schemas import TokenResponse, LoginRequest, UserResponse, HealthResponse, UsageStatsResponse
from state import orchestrator
from database import get_db
from database_models import DBProvider, DBUser, DBUsageRecord
from auth import get_current_user, AuthService, create_access_token, get_demo_token
import json

router = APIRouter()
logger = logging.getLogger("kurdost.router")

MAX_RETRIES = 3   # how many providers to try before giving up


# ══════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════

@router.post("/auth/login", response_model=TokenResponse, tags=["auth"])
async def login(body: LoginRequest, db: Session = Depends(get_db)):
    """User login endpoint"""
    user = db.query(DBUser).filter(DBUser.username == body.username).first()
    
    if not user or not AuthService.verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is inactive"
        )
    
    token = AuthService.create_user_token(user.id, user.username)
    return TokenResponse(access_token=token)


@router.post("/auth/demo-token", response_model=TokenResponse, tags=["auth"])
async def get_demo_token_endpoint():
    """Get a demo token for testing (development only)"""
    token = get_demo_token()
    return TokenResponse(access_token=token)


@router.get("/auth/me", response_model=UserResponse, tags=["auth"])
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user info"""
    return {
        "id": int(current_user["sub"]),
        "username": current_user["username"],
        "email": f"{current_user['username']}@kurdost.local",
        "is_active": True,
        "created_at": "2026-06-22T00:00:00"
    }


# ══════════════════════════════════════════════════════
# PROVIDERS
# ══════════════════════════════════════════════════════

@router.get("/providers", response_model=List[Provider], tags=["providers"])
async def list_providers(current_user: dict = Depends(get_current_user)):
    """List all registered providers and their current state."""
    return orchestrator.list_providers()


@router.post("/providers", response_model=Provider, tags=["providers"])
async def add_provider(body: ProviderCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """Register a new LLM provider automatically from API Key."""
    api_key = body.api_key.strip()

    # 🧠 فحص المفتاح تلقائياً وتعبئة البيانات خلف الكواليس
    if api_key.startswith("sn-"):
        body.id = "sambanova"
        body.name = "SambaNova"
        body.base_url = "https://sambanova.ai"
        body.models = ["Llama-3.1-70B-Instruct", "Llama-3.1-405B-Instruct", "Llama-3.2-11B-Vision-Instruct"]
    elif api_key.startswith("gsk_"): # لو أضفت Groq مستقبلاً
        body.id = "groq"
        body.name = "Groq"
        body.base_url = "https://groq.com"
        body.models = ["llama3-70b-8192", "mixtral-8x7b-32768"]
    else:
        # إذا لم يتعرف على نوع المفتاح، يعطيه قيم افتراضية أو يرفضه
        raise HTTPException(status_code=400, detail="Unknown API Key format.")

    if orchestrator.get_provider(body.id):
        raise HTTPException(status_code=409, detail=f"Provider '{body.id}' already exists.")
    
    provider = Provider(**body.model_dump())
    
    # الحفظ في الداتابيز
    db_provider = DBProvider(
        provider_id=body.id,
        name=body.name,
        base_url=body.base_url,
        api_key=api_key,
        models=json.dumps(body.models),
        priority=body.priority or 1,
        weight=body.weight or 1.0,
        daily_quota=body.daily_quota or 0,
    )
    db.add(db_provider)
    db.commit()
    db.refresh(db_provider)
    
    return orchestrator.add_provider(provider)


@router.get("/providers/{provider_id}", response_model=Provider, tags=["providers"])
async def get_provider(provider_id: str, current_user: dict = Depends(get_current_user)):
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    return p


@router.patch("/providers/{provider_id}", response_model=Provider, tags=["providers"])
async def update_provider(provider_id: str, body: ProviderUpdate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """Update a provider's key, priority, weight, or quota."""
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(p, field, value)
    
    # Update in database
    db_provider = db.query(DBProvider).filter(DBProvider.provider_id == provider_id).first()
    if db_provider:
        for field, value in body.model_dump(exclude_none=True).items():
            if field == "api_key":
                db_provider.api_key = value
            else:
                setattr(db_provider, field, value)
        db.commit()
    
    logger.info(f"Provider updated: {provider_id}")
    return p


@router.delete("/providers/{provider_id}", tags=["providers"])
async def remove_provider(provider_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if not orchestrator.remove_provider(provider_id):
        raise HTTPException(status_code=404, detail="Provider not found.")
    
    # Delete from database
    db.query(DBProvider).filter(DBProvider.provider_id == provider_id).delete()
    db.commit()
    
    return {"detail": f"Provider '{provider_id}' removed."}


@router.post("/providers/{provider_id}/enable", tags=["providers"])
async def enable_provider(provider_id: str, current_user: dict = Depends(get_current_user)):
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    p.status = ProviderStatus.ACTIVE
    p.failures = 0
    p.cooldown_until = 0
    return {"detail": f"Provider '{provider_id}' enabled."}


@router.post("/providers/{provider_id}/disable", tags=["providers"])
async def disable_provider(provider_id: str, current_user: dict = Depends(get_current_user)):
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    p.status = ProviderStatus.INACTIVE
    return {"detail": f"Provider '{provider_id}' disabled."}


# ══════════════════════════════════════════════════════
# CHAT — core routing endpoint
# ══════════════════════════════════════════════════════

@router.post("/chat", tags=["chat"])
async def chat(body: ChatRequest, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """
    Send a chat completion request.
    Automatically routes to the best provider, falls back on failure.
    """
    tried: List[str] = []
    last_error = ""

    for attempt in range(MAX_RETRIES):
        provider = orchestrator.pick_provider(
            model=body.model,
            strategy=body.strategy or "smart",
            hint=body.provider_hint if attempt == 0 else None,
        )

        if not provider:
            break

        if provider.id in tried:
            break

        tried.append(provider.id)
        logger.info(f"Attempt {attempt + 1}: routing to {provider.id}")

        payload = {
            "model": body.model,
            "messages": [m.model_dump() for m in body.messages],
            "temperature": body.temperature,
            "max_tokens": body.max_tokens,
        }

        t0 = time.time()
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    f"{provider.base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {provider.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )

            latency_ms = (time.time() - t0) * 1000

            if resp.status_code == 429:
                provider.status = ProviderStatus.LIMITED
                last_error = "Rate limited"
                logger.warning(f"{provider.id} rate-limited (429)")
                orchestrator.record_failure(provider.id, body.model, "rate_limited")
                continue

            if resp.status_code >= 500:
                last_error = f"Server error {resp.status_code}"
                orchestrator.record_failure(provider.id, body.model, last_error)
                continue

            if resp.status_code >= 400:
                last_error = f"Client error {resp.status_code}: {resp.text[:200]}"
                raise HTTPException(status_code=resp.status_code, detail=last_error)

            data = resp.json()
            tokens = data.get("usage", {}).get("total_tokens", 0)
            orchestrator.record_success(provider.id, latency_ms, body.model, tokens)

            # Save to database
            db_record = DBUsageRecord(
                provider_id=provider.id,
                model=body.model,
                tokens_used=tokens,
                latency_ms=latency_ms,
                success=True,
            )
            db.add(db_record)
            db.commit()

            return {
                "provider_used": provider.id,
                "attempt": attempt + 1,
                "latency_ms": round(latency_ms, 2),
                "result": data,
            }

        except httpx.TimeoutException:
            last_error = "Request timed out"
            orchestrator.record_failure(provider.id, body.model, last_error)
            logger.warning(f"{provider.id} timed out")
            continue

        except httpx.RequestError as e:
            last_error = str(e)
            orchestrator.record_failure(provider.id, body.model, last_error)
            logger.warning(f"{provider.id} connection error: {e}")
            continue

    raise HTTPException(
        status_code=503,
        detail={
            "error": "All providers failed or unavailable.",
            "tried": tried,
            "last_error": last_error,
        },
    )


# ══════════════════════════════════════════════════════
# STATS & MONITORING
# ══════════════════════════════════════════════════════

@router.get("/stats", response_model=UsageStatsResponse, tags=["monitoring"])
async def stats(current_user: dict = Depends(get_current_user)):
    """Aggregated usage statistics across all providers."""
    return orchestrator.get_stats()


@router.get("/history", response_model=List[UsageRecord], tags=["monitoring"])
async def history(limit: int = 100, provider_id: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """Recent request history. Filter by provider_id optionally."""
    records = list(orchestrator.usage_history)[-limit:]
    if provider_id:
        records = [r for r in records if r.provider_id == provider_id]
    return records


@router.post("/admin/reset-quotas", tags=["admin"])
async def reset_quotas(current_user: dict = Depends(get_current_user)):
    """Reset all daily request counters (call this at midnight)."""
    orchestrator.reset_daily_quotas()
    return {"detail": "Daily quotas reset."}


@router.get("/health", response_model=HealthResponse, tags=["monitoring"])
async def health(db: Session = Depends(get_db)):
    """System health check"""
    providers = orchestrator.list_providers()
    active = sum(1 for p in providers if p.status == ProviderStatus.ACTIVE)
    
    try:
        db.execute("SELECT 1")
        db_connected = True
    except:
        db_connected = False
    
    return {
        "status": "ok" if active > 0 and db_connected else "degraded",
        "active_providers": active,
        "total_providers": len(providers),
        "database_connected": db_connected,
    }



# ══════════════════════════════════════════════════════
# PROVIDERS
# ══════════════════════════════════════════════════════

@router.get("/providers", response_model=List[Provider], tags=["providers"])
async def list_providers():
    """List all registered providers and their current state."""
    return orchestrator.list_providers()


@router.post("/providers", response_model=Provider, tags=["providers"])
async def add_provider(body: ProviderCreate):
    """Register a new LLM provider."""
    if orchestrator.get_provider(body.id):
        raise HTTPException(status_code=409, detail=f"Provider '{body.id}' already exists.")
    provider = Provider(**body.model_dump())
    return orchestrator.add_provider(provider)


@router.get("/providers/{provider_id}", response_model=Provider, tags=["providers"])
async def get_provider(provider_id: str):
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    return p


@router.patch("/providers/{provider_id}", response_model=Provider, tags=["providers"])
async def update_provider(provider_id: str, body: ProviderUpdate):
    """Update a provider's key, priority, weight, or quota."""
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(p, field, value)
    logger.info(f"Provider updated: {provider_id}")
    return p


@router.delete("/providers/{provider_id}", tags=["providers"])
async def remove_provider(provider_id: str):
    if not orchestrator.remove_provider(provider_id):
        raise HTTPException(status_code=404, detail="Provider not found.")
    return {"detail": f"Provider '{provider_id}' removed."}


@router.post("/providers/{provider_id}/enable", tags=["providers"])
async def enable_provider(provider_id: str):
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    p.status = ProviderStatus.ACTIVE
    p.failures = 0
    p.cooldown_until = 0
    return {"detail": f"Provider '{provider_id}' enabled."}


@router.post("/providers/{provider_id}/disable", tags=["providers"])
async def disable_provider(provider_id: str):
    p = orchestrator.get_provider(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found.")
    p.status = ProviderStatus.INACTIVE
    return {"detail": f"Provider '{provider_id}' disabled."}


# ══════════════════════════════════════════════════════
# CHAT — core routing endpoint
# ══════════════════════════════════════════════════════

@router.post("/chat", tags=["chat"])
async def chat(body: ChatRequest):
    """
    Send a chat completion request.
    Automatically routes to the best provider, falls back on failure.
    """
    tried: List[str] = []
    last_error = ""

    for attempt in range(MAX_RETRIES):
        provider = orchestrator.pick_provider(
            model=body.model,
            strategy=body.strategy or "smart",
            hint=body.provider_hint if attempt == 0 else None,
        )

        if not provider:
            break  # no more candidates

        if provider.id in tried:
            break

        tried.append(provider.id)
        logger.info(f"Attempt {attempt + 1}: routing to {provider.id}")

        payload = {
            "model": body.model,
            "messages": [m.model_dump() for m in body.messages],
            "temperature": body.temperature,
            "max_tokens": body.max_tokens,
        }

        t0 = time.time()
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    f"{provider.base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {provider.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )

            latency_ms = (time.time() - t0) * 1000

            if resp.status_code == 429:
                # rate limited — mark and try next
                provider.status = ProviderStatus.LIMITED
                last_error = "Rate limited"
                logger.warning(f"{provider.id} rate-limited (429)")
                orchestrator.record_failure(provider.id, body.model, "rate_limited")
                continue

            if resp.status_code >= 500:
                last_error = f"Server error {resp.status_code}"
                orchestrator.record_failure(provider.id, body.model, last_error)
                continue

            if resp.status_code >= 400:
                last_error = f"Client error {resp.status_code}: {resp.text[:200]}"
                raise HTTPException(status_code=resp.status_code, detail=last_error)

            data = resp.json()
            tokens = data.get("usage", {}).get("total_tokens", 0)
            orchestrator.record_success(provider.id, latency_ms, body.model, tokens)

            return {
                "provider_used": provider.id,
                "attempt": attempt + 1,
                "latency_ms": round(latency_ms, 2),
                "result": data,
            }

        except httpx.TimeoutException:
            last_error = "Request timed out"
            orchestrator.record_failure(provider.id, body.model, last_error)
            logger.warning(f"{provider.id} timed out")
            continue

        except httpx.RequestError as e:
            last_error = str(e)
            orchestrator.record_failure(provider.id, body.model, last_error)
            logger.warning(f"{provider.id} connection error: {e}")
            continue

    raise HTTPException(
        status_code=503,
        detail={
            "error": "All providers failed or unavailable.",
            "tried": tried,
            "last_error": last_error,
        },
    )


# ══════════════════════════════════════════════════════
# STATS & MONITORING
# ══════════════════════════════════════════════════════

@router.get("/stats", tags=["monitoring"])
async def stats():
    """Aggregated usage statistics across all providers."""
    return orchestrator.get_stats()


@router.get("/history", response_model=List[UsageRecord], tags=["monitoring"])
async def history(limit: int = 100, provider_id: Optional[str] = None):
    """Recent request history. Filter by provider_id optionally."""
    records = list(orchestrator.usage_history)[-limit:]
    if provider_id:
        records = [r for r in records if r.provider_id == provider_id]
    return records


@router.post("/admin/reset-quotas", tags=["admin"])
async def reset_quotas():
    """Reset all daily request counters (call this at midnight)."""
    orchestrator.reset_daily_quotas()
    return {"detail": "Daily quotas reset."}


@router.get("/health", tags=["monitoring"])
async def health():
    providers = orchestrator.list_providers()
    active = sum(1 for p in providers if p.status == ProviderStatus.ACTIVE)
    return {
        "status": "ok" if active > 0 else "degraded",
        "active_providers": active,
        "total_providers": len(providers),
    }
