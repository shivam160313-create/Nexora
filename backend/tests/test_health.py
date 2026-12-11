"""Test suite validating health check endpoints."""

from fastapi.testclient import TestClient
import httpx
import pytest


def test_health_endpoint_sync(test_client: TestClient) -> None:
    """Test GET /api/v1/health returns status 200 and ok status."""
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "ai_provider" in data
    assert "cloud_provider" in data
    assert "timestamp" in data
    assert "X-Correlation-ID" in response.headers


@pytest.mark.asyncio
async def test_health_endpoint_async(async_client: httpx.AsyncClient) -> None:
    """Test GET /api/v1/health with async client."""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert response.headers.get("X-Correlation-ID") is not None


@pytest.mark.asyncio
async def test_health_detailed_endpoint(async_client: httpx.AsyncClient) -> None:
    """Test GET /api/v1/health/detailed returns database connectivity status."""
    response = await async_client.get("/api/v1/health/detailed")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert "version" in data
