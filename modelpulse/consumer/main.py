"""
ModelPulse Consumer Worker
==========================
Reads from Redis Streams, persists to TimescaleDB,
computes drift scores, and fires alerts.
"""

import asyncio
import json
import logging
import math
import os
import smtplib
import urllib.request
from collections import defaultdict, deque
from datetime import datetime, timezone
from email.mime.text import MIMEText
from typing import Optional

import asyncpg
import redis.asyncio as aioredis

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("consumer")

# ── Config ─────────────────────────────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://modelpulse:modelpulse@localhost:5432/modelpulse")
STREAM_NAME = "predictions"
CONSUMER_GROUP = "modelpulse-consumers"
CONSUMER_NAME = "worker-1"
DRIFT_WINDOW_MINUTES = int(os.getenv("DRIFT_WINDOW_MINUTES", "60"))
DRIFT_THRESHOLD = float(os.getenv("DRIFT_THRESHOLD", "0.2"))
DRIFT_CHECK_EVERY = int(os.getenv("DRIFT_CHECK_EVERY", "50"))  # every N events
ALERT_CHANNEL = os.getenv("ALERT_CHANNEL", "log")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
ALERT_EMAIL_TO = os.getenv("ALERT_EMAIL_TO", "")
ALERT_COOLDOWN_SECONDS = 1800  # 30 minutes

# In-memory state
event_counter: defaultdict = defaultdict(int)
last_alert_time: dict = {}


# ── PSI / Drift Detection ──────────────────────────────────────────────────────

def compute_psi(expected: list, actual: list, buckets: int = 10) -> float:
    """
    Population Stability Index.
    PSI < 0.1  → no drift
    PSI 0.1-0.2 → moderate shift
    PSI > 0.2  → significant drift
    """
    if not expected or not actual:
        return 0.0

    # For categorical outputs, build frequency distributions
    all_cats = set(expected) | set(actual)
    exp_total = len(expected)
    act_total = len(actual)

    psi = 0.0
    for cat in all_cats:
        exp_pct = expected.count(cat) / exp_total
        act_pct = actual.count(cat) / act_total
        # Clamp to avoid log(0)
        exp_pct = max(exp_pct, 1e-4)
        act_pct = max(act_pct, 1e-4)
        psi += (act_pct - exp_pct) * math.log(act_pct / exp_pct)

    return round(psi, 6)


# ── Alerting ───────────────────────────────────────────────────────────────────

def should_alert(model_id: str, version: str) -> bool:
    key = f"{model_id}:{version}"
    last = last_alert_time.get(key, 0)
    now = datetime.now(timezone.utc).timestamp()
    return (now - last) > ALERT_COOLDOWN_SECONDS


def record_alert(model_id: str, version: str):
    key = f"{model_id}:{version}"
    last_alert_time[key] = datetime.now(timezone.utc).timestamp()


def send_slack(model_id: str, version: str, psi: float):
    if not SLACK_WEBHOOK_URL:
        logger.warning("SLACK_WEBHOOK_URL not set")
        return
    message = {
        "text": (
            f":rotating_light: *ModelPulse Drift Alert*\n"
            f"Model: `{model_id}` v`{version}`\n"
            f"PSI Score: *{psi:.4f}* (threshold: {DRIFT_THRESHOLD})\n"
            f"Detected at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"
        )
    }
    try:
        data = json.dumps(message).encode()
        req = urllib.request.Request(SLACK_WEBHOOK_URL, data=data, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=5)
        logger.info(f"Slack alert sent for {model_id}:{version}")
    except Exception as e:
        logger.error(f"Slack alert failed: {e}")


def send_email(model_id: str, version: str, psi: float):
    if not SMTP_USER or not ALERT_EMAIL_TO:
        logger.warning("Email alerting not configured")
        return
    try:
        msg = MIMEText(
            f"ModelPulse Drift Alert\n\n"
            f"Model: {model_id} version {version}\n"
            f"PSI Score: {psi:.4f} (threshold: {DRIFT_THRESHOLD})\n"
            f"Detected at: {datetime.now(timezone.utc).isoformat()}\n\n"
            f"Review your model's prediction distribution."
        )
        msg["Subject"] = f"[ModelPulse] Drift Alert — {model_id} {version}"
        msg["From"] = SMTP_USER
        msg["To"] = ALERT_EMAIL_TO
        with smtplib.SMTP_SSL(SMTP_HOST, 465) as server:
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        logger.info(f"Email alert sent for {model_id}:{version}")
    except Exception as e:
        logger.error(f"Email alert failed: {e}")


def fire_alert(model_id: str, version: str, psi: float):
    if not should_alert(model_id, version):
        return
    record_alert(model_id, version)
    logger.warning(f"DRIFT ALERT: {model_id} {version} PSI={psi:.4f}")
    if ALERT_CHANNEL in ("slack", "both"):
        send_slack(model_id, version, psi)
    if ALERT_CHANNEL in ("email", "both"):
        send_email(model_id, version, psi)


# ── Database helpers ───────────────────────────────────────────────────────────

async def insert_prediction(conn: asyncpg.Connection, event: dict):
    ts = event.get("timestamp", "")
    try:
        parsed_ts = datetime.fromisoformat(ts) if ts else datetime.now(timezone.utc)
    except Exception:
        parsed_ts = datetime.now(timezone.utc)

    await conn.execute("""
        INSERT INTO predictions (model_id, version, input_hash, output, label, latency_ms, confidence, timestamp)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    """,
        event.get("model_id", "unknown"),
        event.get("version", "v1"),
        event.get("input_hash", ""),
        event.get("output", ""),
        event.get("label", ""),
        float(event.get("latency_ms", 0)),
        float(event.get("confidence", 0)),
        parsed_ts,
    )


async def compute_and_store_drift(pool: asyncpg.Pool, model_id: str, version: str):
    async with pool.acquire() as conn:
        # Baseline: events in the hour BEFORE the current window
        baseline_rows = await conn.fetch("""
            SELECT output FROM predictions
            WHERE model_id = $1 AND version = $2
              AND timestamp BETWEEN NOW() - ($3 || ' minutes')::interval * 2
                              AND NOW() - ($3 || ' minutes')::interval
        """, model_id, version, DRIFT_WINDOW_MINUTES)

        current_rows = await conn.fetch("""
            SELECT output FROM predictions
            WHERE model_id = $1 AND version = $2
              AND timestamp > NOW() - ($3 || ' minutes')::interval
        """, model_id, version, DRIFT_WINDOW_MINUTES)

        if len(baseline_rows) < 10 or len(current_rows) < 10:
            return  # Not enough data

        baseline = [r["output"] for r in baseline_rows]
        current = [r["output"] for r in current_rows]
        psi = compute_psi(baseline, current)

        await conn.execute("""
            INSERT INTO drift_scores (model_id, version, psi_score)
            VALUES ($1, $2, $3)
        """, model_id, version, psi)

        if psi > DRIFT_THRESHOLD:
            await conn.execute("""
                INSERT INTO drift_alerts (model_id, version, psi_score)
                VALUES ($1, $2, $3)
            """, model_id, version, psi)
            fire_alert(model_id, version, psi)
        else:
            logger.debug(f"PSI for {model_id}:{version} = {psi:.4f} (OK)")


# ── Main consumer loop ─────────────────────────────────────────────────────────

async def process_message(pool: asyncpg.Pool, msg_id: str, fields: dict, r: aioredis.Redis):
    try:
        async with pool.acquire() as conn:
            await insert_prediction(conn, fields)

        model_key = f"{fields.get('model_id')}:{fields.get('version')}"
        event_counter[model_key] += 1

        if event_counter[model_key] % DRIFT_CHECK_EVERY == 0:
            asyncio.create_task(
                compute_and_store_drift(pool, fields.get("model_id", ""), fields.get("version", ""))
            )

        await r.xack(STREAM_NAME, CONSUMER_GROUP, msg_id)

    except Exception as e:
        logger.error(f"Failed to process message {msg_id}: {e}")
        # After 3 failed attempts the message stays in PEL — we handle it in the
        # dead-letter sweep below.


async def dead_letter_sweep(pool: asyncpg.Pool, r: aioredis.Redis):
    """Move messages stuck in PEL for > 5 minutes to failed_events table."""
    while True:
        await asyncio.sleep(300)  # every 5 minutes
        try:
            pending = await r.xpending_range(STREAM_NAME, CONSUMER_GROUP, "-", "+", 100)
            now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
            for entry in pending:
                age_ms = now_ms - entry["time_since_delivered"]
                if age_ms > 300_000 and entry["times_delivered"] >= 3:
                    msgs = await r.xrange(STREAM_NAME, entry["message_id"], entry["message_id"], count=1)
                    if msgs:
                        raw = json.dumps(dict(msgs[0][1]))
                        async with pool.acquire() as conn:
                            await conn.execute(
                                "INSERT INTO failed_events (raw_payload, error) VALUES ($1::jsonb, $2)",
                                raw, "max_retries_exceeded"
                            )
                        await r.xack(STREAM_NAME, CONSUMER_GROUP, entry["message_id"])
                        logger.warning(f"Dead-lettered message {entry['message_id']}")
        except Exception as e:
            logger.error(f"Dead-letter sweep error: {e}")


async def main():
    logger.info("Starting ModelPulse consumer...")
    r = aioredis.from_url(REDIS_URL, decode_responses=True)
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)

    # Ensure consumer group exists
    try:
        await r.xgroup_create(STREAM_NAME, CONSUMER_GROUP, id="0", mkstream=True)
        logger.info(f"Created consumer group '{CONSUMER_GROUP}'")
    except Exception:
        logger.info(f"Consumer group '{CONSUMER_GROUP}' already exists")

    asyncio.create_task(dead_letter_sweep(pool, r))
    logger.info(f"Listening on stream '{STREAM_NAME}'...")

    while True:
        try:
            results = await r.xreadgroup(
                CONSUMER_GROUP,
                CONSUMER_NAME,
                {STREAM_NAME: ">"},
                count=50,
                block=2000,
            )
            if results:
                for stream, messages in results:
                    for msg_id, fields in messages:
                        await process_message(pool, msg_id, fields, r)
        except Exception as e:
            logger.error(f"Stream read error: {e}")
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())
