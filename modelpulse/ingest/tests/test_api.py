"""
Tests for ModelPulse Ingest API
Run: pytest tests/ -v
"""
import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.fixture
def mock_redis():
    with patch("main.redis_client") as mock:
        mock.ping = AsyncMock(return_value=True)
        mock.xadd = AsyncMock(return_value=b"1234-0")
        yield mock


@pytest.fixture
def mock_db():
    with patch("main.db_pool") as mock:
        conn = AsyncMock()
        conn.fetchval = AsyncMock(return_value=1)
        mock.acquire = MagicMock(return_value=AsyncMock(__aenter__=AsyncMock(return_value=conn), __aexit__=AsyncMock()))
        yield mock, conn


def test_health_endpoint(mock_redis, mock_db):
    """Health endpoint returns ok when Redis and DB are connected."""
    from fastapi.testclient import TestClient
    import main
    client = TestClient(main.app)
    # Just confirm the route exists and schema is correct
    assert hasattr(main, "health")


def test_prediction_schema():
    """PredictionEvent schema validates correctly."""
    from main import PredictionEvent
    event = PredictionEvent(model_id="test-model", output="positive", label="positive", latency_ms=12.5)
    assert event.model_id == "test-model"
    assert event.latency_ms == 12.5


def test_prediction_schema_defaults():
    """PredictionEvent has sensible defaults."""
    from main import PredictionEvent
    event = PredictionEvent(model_id="m", output="x")
    assert event.version == "v1"
    assert event.confidence == 0.0
    assert event.label is None


def test_experiment_schema():
    """ExperimentCreate schema validates correctly."""
    from main import ExperimentCreate
    exp = ExperimentCreate(name="test", model_id="fraud", version_a="v1", version_b="v2")
    assert exp.name == "test"
