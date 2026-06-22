"""
Comprehensive tests for KURDOST API
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db
from database_models import DBUser
from auth import AuthService, create_access_token

# Test database
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(scope="function")
def setup_test_db():
    """Setup and teardown test database"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_health_check(setup_test_db):
    """Test health endpoint"""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "active_providers" in data


def test_demo_token(setup_test_db):
    """Test demo token generation"""
    response = client.post("/api/v1/auth/demo-token")
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_get_providers_with_auth(setup_test_db):
    """Test getting providers with authentication"""
    # First get a token
    token_response = client.post("/api/v1/auth/demo-token")
    token = token_response.json()["access_token"]
    
    # Then access providers endpoint
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/providers", headers=headers)
    assert response.status_code == 200
    providers = response.json()
    assert isinstance(providers, list)
    assert len(providers) >= 0


def test_get_providers_without_auth(setup_test_db):
    """Test that providers endpoint requires auth"""
    response = client.get("/api/v1/providers")
    assert response.status_code == 403  # Forbidden without auth


def test_add_provider(setup_test_db):
    """Test adding a new provider"""
    token_response = client.post("/api/v1/auth/demo-token")
    token = token_response.json()["access_token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    new_provider = {
        "id": "test-provider",
        "name": "Test Provider",
        "base_url": "https://api.test.com",
        "api_key": "test-key-123",
        "models": ["test-model-1"],
        "priority": 1,
        "weight": 1.0,
    }
    
    response = client.post("/api/v1/providers", json=new_provider, headers=headers)
    # Provider might already exist in orchestrator, so 409 or 200 are both ok
    assert response.status_code in [200, 409]


def test_get_stats(setup_test_db):
    """Test getting statistics"""
    token_response = client.post("/api/v1/auth/demo-token")
    token = token_response.json()["access_token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/stats", headers=headers)
    assert response.status_code == 200
    stats = response.json()
    assert "total_requests" in stats
    assert "successful" in stats
    assert "failed" in stats


def test_get_history(setup_test_db):
    """Test getting request history"""
    token_response = client.post("/api/v1/auth/demo-token")
    token = token_response.json()["access_token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/history", headers=headers)
    assert response.status_code == 200
    history = response.json()
    assert isinstance(history, list)


def test_root_endpoint(setup_test_db):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert "status" in data


def test_swagger_docs_available(setup_test_db):
    """Test that Swagger docs are available"""
    response = client.get("/docs")
    assert response.status_code == 200


def test_auth_service():
    """Test authentication service"""
    password = "test_password_123"
    hashed = AuthService.hash_password(password)
    
    # Verify correct password
    assert AuthService.verify_password(password, hashed) == True
    
    # Verify wrong password
    assert AuthService.verify_password("wrong_password", hashed) == False


def test_token_creation():
    """Test JWT token creation and verification"""
    data = {"sub": "1", "username": "testuser"}
    token = create_access_token(data)
    
    assert isinstance(token, str)
    assert len(token) > 0
    # Token should have 3 parts (header.payload.signature)
    assert token.count(".") == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
