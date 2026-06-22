"""
Orchestrator state — all in-memory.
Handles: provider registry, smart routing, failover, rate-limit tracking,
         health checks, and usage history.
"""

import asyncio
import time
import random
import logging
from typing import Dict, List, Optional
from collections import deque

from models import Provider, ProviderStatus, UsageRecord, RoutingStrategy

logger = logging.getLogger("kurdost.state")

# Cooldown duration (seconds) after N consecutive failures
COOLDOWN_SECONDS = 60
FAILURE_THRESHOLD = 3
HEALTH_CHECK_INTERVAL = 30   # seconds between health pings
MAX_HISTORY = 1000           # max usage records kept in memory


class OrchestratorState:
    def __init__(self):
        self.providers: Dict[str, Provider] = {}
        self.usage_history: deque = deque(maxlen=MAX_HISTORY)
        self._rr_index: int = 0          # round-robin cursor
        self._lock = asyncio.Lock()

    # ──────────────────────────────────────────────
    # Provider management
    # ──────────────────────────────────────────────

    def add_provider(self, provider: Provider) -> Provider:
        self.providers[provider.id] = provider
        logger.info(f"Provider added: {provider.id}")
        return provider

    def remove_provider(self, provider_id: str) -> bool:
        if provider_id not in self.providers:
            return False
        del self.providers[provider_id]
        logger.info(f"Provider removed: {provider_id}")
        return True

    def get_provider(self, provider_id: str) -> Optional[Provider]:
        return self.providers.get(provider_id)

    def list_providers(self) -> List[Provider]:
        return list(self.providers.values())

    # ──────────────────────────────────────────────
    # Routing
    # ──────────────────────────────────────────────

    def _available_providers(self, model: Optional[str] = None) -> List[Provider]:
        """Return providers that are usable right now."""
        now = time.time()
        result = []
        for p in self.providers.values():
            # release cooldown if time has passed
            if p.status == ProviderStatus.COOLDOWN and now >= p.cooldown_until:
                p.status = ProviderStatus.ACTIVE
                p.failures = 0
                logger.info(f"Provider {p.id} released from cooldown")

            if p.status in (ProviderStatus.INACTIVE, ProviderStatus.COOLDOWN):
                continue

            # check daily quota
            if p.daily_quota is not None and p.requests_today >= p.daily_quota:
                p.status = ProviderStatus.LIMITED
                continue

            # filter by model if requested
            if model and p.models and model not in p.models:
                continue

            result.append(p)
        return result

    def pick_provider(
        self,
        model: Optional[str] = None,
        strategy: str = RoutingStrategy.SMART,
        hint: Optional[str] = None,
    ) -> Optional[Provider]:
        """Select the best provider according to strategy."""
        # honour explicit hint first
        if hint and hint in self.providers:
            p = self.providers[hint]
            if p.status == ProviderStatus.ACTIVE:
                return p

        candidates = self._available_providers(model)
        if not candidates:
            return None

        if strategy == RoutingStrategy.PRIORITY:
            return min(candidates, key=lambda p: p.priority)

        if strategy == RoutingStrategy.LOWEST_LATENCY:
            return min(candidates, key=lambda p: p.avg_latency_ms if p.avg_latency_ms > 0 else float("inf"))

        if strategy == RoutingStrategy.ROUND_ROBIN:
            p = candidates[self._rr_index % len(candidates)]
            self._rr_index += 1
            return p

        # SMART (default): weighted score combining priority, latency, failure rate
        def score(p: Provider) -> float:
            latency_score = 1.0 / (p.avg_latency_ms + 1)   # lower latency = higher score
            failure_penalty = p.failures * 0.2
            priority_score = 1.0 / p.priority
            weight = p.weight
            return (latency_score + priority_score) * weight - failure_penalty

        return max(candidates, key=score)

    # ──────────────────────────────────────────────
    # Recording outcomes
    # ──────────────────────────────────────────────

    def record_success(self, provider_id: str, latency_ms: float, model: str, tokens: int = 0):
        p = self.providers.get(provider_id)
        if not p:
            return
        p.total_requests += 1
        p.requests_today += 1
        p.last_success = time.time()
        p.failures = 0
        # rolling average latency
        if p.avg_latency_ms == 0:
            p.avg_latency_ms = latency_ms
        else:
            p.avg_latency_ms = p.avg_latency_ms * 0.8 + latency_ms * 0.2

        # restore to active if it was limited and now quota is ok
        if p.status == ProviderStatus.LIMITED:
            if p.daily_quota is None or p.requests_today < p.daily_quota:
                p.status = ProviderStatus.ACTIVE

        record = UsageRecord(
            provider_id=provider_id,
            model=model,
            tokens_used=tokens,
            latency_ms=latency_ms,
            success=True,
        )
        self.usage_history.append(record)
        logger.debug(f"✅ {provider_id} — {latency_ms:.0f}ms — {tokens} tokens")

    def record_failure(self, provider_id: str, model: str, error: str = ""):
        p = self.providers.get(provider_id)
        if not p:
            return
        p.total_requests += 1
        p.requests_today += 1
        p.failures += 1
        p.last_failure = time.time()

        if p.failures >= FAILURE_THRESHOLD:
            p.status = ProviderStatus.COOLDOWN
            p.cooldown_until = time.time() + COOLDOWN_SECONDS
            logger.warning(f"⚠️  {provider_id} entered cooldown for {COOLDOWN_SECONDS}s after {p.failures} failures")

        record = UsageRecord(
            provider_id=provider_id,
            model=model,
            success=False,
            error=error,
        )
        self.usage_history.append(record)

    # ──────────────────────────────────────────────
    # Failover helper
    # ──────────────────────────────────────────────

    def get_failover_chain(self, model: Optional[str], exclude: List[str]) -> List[Provider]:
        """Return ordered providers to try after primary fails."""
        candidates = [
            p for p in self._available_providers(model)
            if p.id not in exclude
        ]
        return sorted(candidates, key=lambda p: (p.priority, p.avg_latency_ms))

    # ──────────────────────────────────────────────
    # Stats
    # ──────────────────────────────────────────────

    def get_stats(self) -> dict:
        history = list(self.usage_history)
        successful = [r for r in history if r.success]
        failed = [r for r in history if not r.success]
        return {
            "total_requests": len(history),
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": round(len(successful) / max(len(history), 1) * 100, 2),
            "avg_latency_ms": round(
                sum(r.latency_ms for r in successful) / max(len(successful), 1), 2
            ),
            "providers": {
                p.id: {
                    "status": p.status,
                    "requests_today": p.requests_today,
                    "total_requests": p.total_requests,
                    "avg_latency_ms": round(p.avg_latency_ms, 2),
                    "failures": p.failures,
                    "quota_used": f"{p.requests_today}/{p.daily_quota or '∞'}",
                }
                for p in self.providers.values()
            },
        }

    # ──────────────────────────────────────────────
    # Background health check
    # ──────────────────────────────────────────────

    async def health_check_loop(self):
        import httpx
        while True:
            await asyncio.sleep(HEALTH_CHECK_INTERVAL)
            for p in list(self.providers.values()):
                if p.status == ProviderStatus.INACTIVE:
                    continue
                try:
                    async with httpx.AsyncClient(timeout=5) as client:
                        r = await client.get(p.base_url.rstrip("/") + "/models",
                                             headers={"Authorization": f"Bearer {p.api_key}"})
                        if r.status_code < 500:
                            if p.status == ProviderStatus.COOLDOWN and time.time() >= p.cooldown_until:
                                p.status = ProviderStatus.ACTIVE
                                p.failures = 0
                                logger.info(f"✅ Health check passed — {p.id} restored")
                except Exception as e:
                    logger.debug(f"Health check failed for {p.id}: {e}")

    # ──────────────────────────────────────────────
    # Daily quota reset (call at midnight or on demand)
    # ──────────────────────────────────────────────

    def reset_daily_quotas(self):
        for p in self.providers.values():
            p.requests_today = 0
            if p.status == ProviderStatus.LIMITED:
                p.status = ProviderStatus.ACTIVE
        logger.info("Daily quotas reset for all providers")


# Global singleton
orchestrator = OrchestratorState()

# ── Seed with default providers (demo — replace keys via API) ──
_defaults = [
    {
        "id": "groq",
        "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key": "YOUR_GROQ_KEY",
        "models": ["llama3-8b-8192", "llama3-70b-8192", "mixtral-8x7b-32768"],
        "priority": 1,
        "weight": 2.0,
    },
    {
        "id": "sambanova",
        "name": "SambaNova",
        "base_url": "https://api.sambanova.ai/v1",
        "api_key": "YOUR_SAMBANOVA_KEY",
        "models": ["Meta-Llama-3.1-8B-Instruct", "Meta-Llama-3.1-70B-Instruct"],
        "priority": 2,
        "weight": 1.5,
    },
    {
        "id": "openrouter",
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key": "YOUR_OPENROUTER_KEY",
        "models": [],
        "priority": 3,
        "weight": 1.0,
    },
    {
        "id": "together",
        "name": "Together AI",
        "base_url": "https://api.together.xyz/v1",
        "api_key": "YOUR_TOGETHER_KEY",
        "models": [],
        "priority": 3,
        "weight": 1.0,
    },
]

for _d in _defaults:
    orchestrator.add_provider(Provider(**_d))
