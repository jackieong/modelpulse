"""
demo_producer.py
================
Generates synthetic prediction telemetry for ModelPulse demo mode.
Simulates 2 models, 500 events each, with drift injected at the halfway point.

Usage:
    pip install redis
    python demo_producer.py --redis-url redis://localhost:6379
"""

import argparse
import hashlib
import json
import random
import time
import os
from datetime import datetime, timezone, timedelta

import redis


MODELS = [
    {"model_id": "fraud-detector", "version": "v2.1"},
    {"model_id": "sentiment-classifier", "version": "v1.4"},
]

FRAUD_LABELS = ["fraud", "legit"]
SENTIMENT_LABELS = ["positive", "negative", "neutral"]


def make_fraud_event(i: int, drifted: bool, timestamp: datetime) -> dict:
    if drifted:
        # Drift: model starts predicting fraud much more than actual base rate
        output = random.choices(FRAUD_LABELS, weights=[0.7, 0.3])[0]
        label = random.choices(FRAUD_LABELS, weights=[0.15, 0.85])[0]
    else:
        output = random.choices(FRAUD_LABELS, weights=[0.15, 0.85])[0]
        label = random.choices(FRAUD_LABELS, weights=[0.15, 0.85])[0]

    input_str = f"transaction_{i}_{random.randint(1000, 9999)}"
    return {
        "model_id": "fraud-detector",
        "version": "v2.1",
        "input_hash": hashlib.sha256(input_str.encode()).hexdigest()[:16],
        "output": output,
        "label": label,
        "latency_ms": round(random.gauss(45, 10 if not drifted else 25), 2),
        "confidence": round(random.uniform(0.6, 0.99), 3),
        "timestamp": timestamp.isoformat(),
    }


def make_sentiment_event(i: int, drifted: bool, timestamp: datetime) -> dict:
    if drifted:
        output = random.choices(SENTIMENT_LABELS, weights=[0.1, 0.8, 0.1])[0]
        label = random.choices(SENTIMENT_LABELS, weights=[0.5, 0.3, 0.2])[0]
    else:
        output = random.choices(SENTIMENT_LABELS, weights=[0.5, 0.3, 0.2])[0]
        label = random.choices(SENTIMENT_LABELS, weights=[0.5, 0.3, 0.2])[0]

    input_str = f"review_{i}_{random.randint(1000, 9999)}"
    return {
        "model_id": "sentiment-classifier",
        "version": "v1.4",
        "input_hash": hashlib.sha256(input_str.encode()).hexdigest()[:16],
        "output": output,
        "label": label,
        "latency_ms": round(random.gauss(120, 15 if not drifted else 60), 2),
        "confidence": round(random.uniform(0.55, 0.98), 3),
        "timestamp": timestamp.isoformat(),
    }


def generate_events(n: int = 500, days_back: int = 7) -> list:
    events = []
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days_back)
    total_seconds = days_back * 86400

    for i in range(n):
        frac = i / n
        drifted = frac > 0.55  # drift kicks in after 55% of events
        ts = start + timedelta(seconds=frac * total_seconds)
        events.append(make_fraud_event(i, drifted, ts))
        events.append(make_sentiment_event(i, drifted, ts))

    return events


def seed_experiments(r: redis.Redis):
    """Publish a pre-configured experiment via a separate stream."""
    experiment = {
        "action": "create_experiment",
        "name": "Fraud Detector v2.1 vs v2.0",
        "model_id": "fraud-detector",
        "version_a": "v2.0",
        "version_b": "v2.1",
    }
    r.xadd("experiments", {k: str(v) for k, v in experiment.items()})


def main():
    parser = argparse.ArgumentParser(description="ModelPulse demo data producer")
    parser.add_argument("--redis-url", default=os.getenv("REDIS_URL", "redis://localhost:6379"))
    parser.add_argument("--events", type=int, default=500)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--stream", default="predictions")
    parser.add_argument("--delay", type=float, default=0.0, help="Delay between events in seconds (for live simulation)")
    args = parser.parse_args()

    r = redis.from_url(args.redis_url, decode_responses=True)
    r.ping()
    print(f"Connected to Redis at {args.redis_url}")

    events = generate_events(args.events, args.days)
    print(f"Publishing {len(events)} synthetic events to stream '{args.stream}'...")

    for idx, event in enumerate(events):
        r.xadd(args.stream, {k: str(v) for k, v in event.items()})
        if args.delay > 0:
            time.sleep(args.delay)
        if (idx + 1) % 100 == 0:
            print(f"  Published {idx + 1}/{len(events)} events")

    seed_experiments(r)
    print(f"\nDone! Published {len(events)} events + 1 demo experiment.")
    print("Open http://localhost:3000 to view the dashboard.")


if __name__ == "__main__":
    main()
