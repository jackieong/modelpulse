"""
Tests for ModelPulse SDK
Run: pytest tests/ -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import modelp
from unittest.mock import patch, MagicMock


def test_log_without_init_returns_false():
    """log() before init() returns False gracefully."""
    modelp._config = {}
    result = modelp.log(input="test", output="positive")
    assert result is False


def test_init_sets_config():
    """init() correctly sets model_id and version."""
    with patch("modelp._init_redis"):
        modelp.init(model_id="test-model", version="v1.0")
    assert modelp._config["model_id"] == "test-model"
    assert modelp._config["version"] == "v1.0"


def test_log_hashes_input():
    """log() hashes the input before sending."""
    published = {}

    def fake_redis_log(payload):
        published.update(payload)
        return True

    modelp._config = {
        "model_id": "test", "version": "v1",
        "redis_url": "redis://localhost:6379", "stream_name": "predictions",
    }

    with patch("modelp._log_via_redis", side_effect=fake_redis_log):
        modelp.log(input="sensitive_user_data", output="positive")

    # The input_hash should not equal the raw input
    assert "input_hash" in published
    assert published["input_hash"] != "sensitive_user_data"
    assert len(published["input_hash"]) == 16


def test_log_handles_redis_failure_gracefully():
    """log() returns False but does NOT raise when Redis is down."""
    modelp._config = {
        "model_id": "test", "version": "v1",
        "redis_url": "redis://localhost:6379", "stream_name": "predictions",
    }
    modelp._redis_client = None

    with patch("modelp._init_redis"):  # init fails silently
        result = modelp.log(input="x", output="y")

    assert result is False  # Should fail silently, not raise


def test_log_payload_structure():
    """log() produces correctly structured payload."""
    captured = {}

    def capture(payload):
        captured.update(payload)
        return True

    modelp._config = {
        "model_id": "fraud-detector", "version": "v2",
        "redis_url": "redis://localhost:6379", "stream_name": "predictions",
    }

    with patch("modelp._log_via_redis", side_effect=capture):
        modelp.log(input="tx_123", output="fraud", label="legit", latency_ms=45.2, confidence=0.87)

    assert captured["model_id"] == "fraud-detector"
    assert captured["version"] == "v2"
    assert captured["output"] == "fraud"
    assert captured["label"] == "legit"
    assert float(captured["latency_ms"]) == 45.2
