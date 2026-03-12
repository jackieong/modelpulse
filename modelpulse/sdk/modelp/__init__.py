"""
ModelPulse SDK
==============
Instrument your ML models with 3 lines of code.

Usage:
    import modelp
    modelp.init(model_id="my-classifier", version="v1.2")
    modelp.log(input="hello", output="positive", label="positive", latency_ms=12.4)
"""

import hashlib
import json
import time
import os
import threading
import logging
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("modelp")

_config: dict = {}
_redis_client = None
_lock = threading.Lock()


def init(
    model_id: str,
    version: str = "v1",
    redis_url: str = None,
    api_url: str = None,
    stream_name: str = "predictions",
):
    """
    Initialize the ModelPulse SDK.

    Args:
        model_id:    Unique identifier for your model (e.g. "fraud-classifier")
        version:     Model version string (e.g. "v1.2")
        redis_url:   Redis connection URL. Defaults to REDIS_URL env var or redis://localhost:6379
        api_url:     Ingest API URL (alternative to direct Redis). Defaults to MODELPULSE_API_URL env var.
        stream_name: Redis stream name (default: "predictions")
    """
    global _config, _redis_client

    _config = {
        "model_id": model_id,
        "version": version,
        "redis_url": redis_url or os.getenv("REDIS_URL", "redis://localhost:6379"),
        "api_url": api_url or os.getenv("MODELPULSE_API_URL"),
        "stream_name": stream_name,
    }

    if not _config["api_url"]:
        _init_redis()


def _init_redis():
    global _redis_client
    try:
        import redis
        _redis_client = redis.from_url(_config["redis_url"], decode_responses=True)
        _redis_client.ping()
        logger.info(f"[ModelPulse] Connected to Redis at {_config['redis_url']}")
    except Exception as e:
        logger.warning(f"[ModelPulse] Redis connection failed: {e}. Logs will be silently dropped.")
        _redis_client = None


def log(
    input: Any,
    output: Any,
    label: Optional[Any] = None,
    latency_ms: Optional[float] = None,
    confidence: Optional[float] = None,
    model_id: Optional[str] = None,
    version: Optional[str] = None,
    timestamp: Optional[datetime] = None,
) -> bool:
    """
    Log a single prediction event.

    Args:
        input:       The model input (will be hashed for privacy)
        output:      The model's prediction / output
        label:       Ground truth label (optional, can be sent later)
        latency_ms:  Inference latency in milliseconds
        confidence:  Model confidence score (0.0 - 1.0)
        model_id:    Override the model_id set in init()
        version:     Override the version set in init()
        timestamp:   Override the event timestamp (defaults to now)

    Returns:
        True if logged successfully, False otherwise
    """
    if not _config:
        logger.warning("[ModelPulse] Call modelp.init() before modelp.log()")
        return False

    try:
        input_str = json.dumps(input, default=str) if not isinstance(input, str) else input
        input_hash = hashlib.sha256(input_str.encode()).hexdigest()[:16]

        payload = {
            "model_id": model_id or _config.get("model_id", "unknown"),
            "version": version or _config.get("version", "v1"),
            "input_hash": input_hash,
            "output": str(output),
            "label": str(label) if label is not None else "",
            "latency_ms": float(latency_ms) if latency_ms is not None else 0.0,
            "confidence": float(confidence) if confidence is not None else 0.0,
            "timestamp": (timestamp or datetime.now(timezone.utc)).isoformat(),
        }

        if _config.get("api_url"):
            return _log_via_api(payload)
        else:
            return _log_via_redis(payload)

    except Exception as e:
        logger.warning(f"[ModelPulse] Failed to log event: {e}")
        return False


def _log_via_redis(payload: dict) -> bool:
    global _redis_client
    with _lock:
        if _redis_client is None:
            _init_redis()
        if _redis_client is None:
            return False
        try:
            _redis_client.xadd(_config["stream_name"], {k: str(v) for k, v in payload.items()})
            return True
        except Exception as e:
            logger.warning(f"[ModelPulse] Redis xadd failed: {e}")
            _redis_client = None
            return False


def _log_via_api(payload: dict) -> bool:
    try:
        import urllib.request
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{_config['api_url']}/log",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=2) as resp:
            return resp.status == 200
    except Exception as e:
        logger.warning(f"[ModelPulse] API log failed: {e}")
        return False
