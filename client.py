#!/usr/bin/env python
"""
KURDOST API Client Library
Easy-to-use client for interacting with KURDOST API
"""

import httpx
from typing import List, Optional, Dict, Any
import json


class KurdostClient:
    """Client for KURDOST API"""
    
    def __init__(self, base_url: str = "http://localhost:8000", token: Optional[str] = None):
        self.base_url = base_url
        self.token = token
        self.client = httpx.Client(base_url=base_url)
        
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def get_demo_token(self) -> str:
        """Get a demo token for testing"""
        response = self.client.post("/api/v1/auth/demo-token")
        response.raise_for_status()
        data = response.json()
        self.token = data["access_token"]
        self.client.headers.update({"Authorization": f"Bearer {self.token}"})
        return self.token
    
    def get_providers(self) -> List[Dict[str, Any]]:
        """Get list of all providers"""
        response = self.client.get("/api/v1/providers")
        response.raise_for_status()
        return response.json()
    
    def get_provider(self, provider_id: str) -> Dict[str, Any]:
        """Get details of a specific provider"""
        response = self.client.get(f"/api/v1/providers/{provider_id}")
        response.raise_for_status()
        return response.json()
    
    def add_provider(self, provider_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a new provider"""
        response = self.client.post("/api/v1/providers", json=provider_data)
        response.raise_for_status()
        return response.json()
    
    def update_provider(self, provider_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a provider"""
        response = self.client.patch(f"/api/v1/providers/{provider_id}", json=update_data)
        response.raise_for_status()
        return response.json()
    
    def delete_provider(self, provider_id: str) -> Dict[str, Any]:
        """Delete a provider"""
        response = self.client.delete(f"/api/v1/providers/{provider_id}")
        response.raise_for_status()
        return response.json()
    
    def enable_provider(self, provider_id: str) -> Dict[str, Any]:
        """Enable a provider"""
        response = self.client.post(f"/api/v1/providers/{provider_id}/enable")
        response.raise_for_status()
        return response.json()
    
    def disable_provider(self, provider_id: str) -> Dict[str, Any]:
        """Disable a provider"""
        response = self.client.post(f"/api/v1/providers/{provider_id}/disable")
        response.raise_for_status()
        return response.json()
    
    def chat(self, model: str, messages: List[Dict[str, str]], 
             temperature: float = 0.7, max_tokens: int = 1024,
             provider_hint: Optional[str] = None, strategy: str = "smart") -> Dict[str, Any]:
        """Send a chat request"""
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "provider_hint": provider_hint,
            "strategy": strategy,
        }
        response = self.client.post("/api/v1/chat", json=payload)
        response.raise_for_status()
        return response.json()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get usage statistics"""
        response = self.client.get("/api/v1/stats")
        response.raise_for_status()
        return response.json()
    
    def get_history(self, limit: int = 100, provider_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get request history"""
        params = {"limit": limit}
        if provider_id:
            params["provider_id"] = provider_id
        response = self.client.get("/api/v1/history", params=params)
        response.raise_for_status()
        return response.json()
    
    def get_health(self) -> Dict[str, Any]:
        """Get system health status"""
        response = self.client.get("/api/v1/health")
        response.raise_for_status()
        return response.json()
    
    def reset_quotas(self) -> Dict[str, Any]:
        """Reset daily quotas"""
        response = self.client.post("/api/v1/admin/reset-quotas")
        response.raise_for_status()
        return response.json()
    
    def close(self):
        """Close the client"""
        self.client.close()


# Example usage
if __name__ == "__main__":
    # Initialize client
    client = KurdostClient()
    
    # Get demo token
    print("🔑 Getting demo token...")
    token = client.get_demo_token()
    print(f"✅ Token: {token[:20]}...")
    
    # List providers
    print("\n📋 Getting providers...")
    providers = client.get_providers()
    print(f"✅ Found {len(providers)} providers")
    
    # Get stats
    print("\n📊 Getting stats...")
    stats = client.get_stats()
    print(f"✅ Total requests: {stats['total_requests']}")
    print(f"✅ Success rate: {stats['success_rate']}%")
    
    # Get health
    print("\n🏥 Getting health status...")
    health = client.get_health()
    print(f"✅ Status: {health['status']}")
    print(f"✅ Active providers: {health['active_providers']}/{health['total_providers']}")
    
    client.close()
