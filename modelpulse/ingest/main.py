"""
ModelPulse Ingest API
FastAPI service that receives telemetry and publishes to Redis Streams.
"""

import json
import os
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

import redis.asyncio as aioredis
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import asyncpg

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ingest")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://modelpulse:modelpulse@localhost:5432/modelpulse")
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"
STREAM_NAME = "predictions"

redis_client: aioredis.Redis = None
db_pool: asyncpg.Pool = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client, db_pool
    redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
    db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    logger.info("Connected to Redis and TimescaleDB")

    if DEMO_MODE:
        logger.info("DEMO_MODE enabled — seeding synthetic data...")
        import subprocess, sys
        subprocess.Popen([sys.executable, "/app/../sdk/demo_producer.py", "--redis-url", REDIS_URL])

    yield

    await redis_client.aclose()
    await db_pool.close()


app = FastAPI(title="ModelPulse Ingest API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Schemas ────────────────────────────────────────────────────────────────────

class PredictionEvent(BaseModel):
    model_id: str
    version: str = "v1"
    input_hash: Optional[str] = None
    output: str
    label: Optional[str] = None
    latency_ms: float = 0.0
    confidence: float = 0.0
    timestamp: Optional[str] = None


class ExperimentCreate(BaseModel):
    name: str
    model_id: str
    version_a: str
    version_b: str


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    try:
        await redis_client.ping()
        async with db_pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return {"status": "ok", "redis": "connected", "db": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/log", status_code=202)
async def log_prediction(event: PredictionEvent):
    payload = event.model_dump()
    if not payload.get("timestamp"):
        payload["timestamp"] = datetime.now(timezone.utc).isoformat()

    try:
        await redis_client.xadd(STREAM_NAME, {k: str(v) for k, v in payload.items()})
        return {"status": "accepted"}
    except Exception as e:
        logger.error(f"Failed to publish to Redis: {e}")
        raise HTTPException(status_code=503, detail="Stream unavailable")


@app.get("/models")
async def list_models():
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT DISTINCT model_id, version FROM predictions ORDER BY model_id, version"
        )
    return [{"model_id": r["model_id"], "version": r["version"]} for r in rows]


@app.get("/metrics/{model_id}")
async def get_metrics(model_id: str, version: Optional[str] = None, window_minutes: int = 60):
    version_filter = "AND version = $3" if version else ""
    params = [model_id, window_minutes]
    if version:
        params.append(version)

    async with db_pool.acquire() as conn:
        latency_rows = await conn.fetch(f"""
            SELECT
                time_bucket('5 minutes', timestamp) AS bucket,
                percentile_cont(0.50) WITHIN GROUP (ORDER BY latency_ms) AS p50,
                percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95,
                percentile_cont(0.99) WITHIN GROUP (ORDER BY latency_ms) AS p99,
                COUNT(*) AS total
            FROM predictions
            WHERE model_id = $1
              AND timestamp > NOW() - ($2 || ' minutes')::interval
              {version_filter}
            GROUP BY bucket
            ORDER BY bucket
        """, *params)

        drift_rows = await conn.fetch(f"""
            SELECT computed_at, psi_score
            FROM drift_scores
            WHERE model_id = $1
            ORDER BY computed_at DESC
            LIMIT 50
        """, model_id)

        error_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) FILTER (WHERE output != label AND label != '') AS errors,
                COUNT(*) AS total
            FROM predictions
            WHERE model_id = $1
              AND timestamp > NOW() - ($2 || ' minutes')::interval
              {version_filter}
        """, *params)

    error_rate = 0.0
    if error_row and error_row["total"] > 0:
        error_rate = round(error_row["errors"] / error_row["total"] * 100, 2)

    return {
        "model_id": model_id,
        "version": version,
        "latency": [
            {
                "time": r["bucket"].isoformat(),
                "p50": round(r["p50"] or 0, 2),
                "p95": round(r["p95"] or 0, 2),
                "p99": round(r["p99"] or 0, 2),
                "count": r["total"],
            }
            for r in latency_rows
        ],
        "drift": [
            {"time": r["computed_at"].isoformat(), "psi": round(r["psi_score"], 4)}
            for r in drift_rows
        ],
        "error_rate": error_rate,
    }


@app.get("/confusion/{model_id}")
async def get_confusion(model_id: str, version: Optional[str] = None, limit: int = 500):
    version_filter = "AND version = $2" if version else ""
    params = [model_id]
    if version:
        params.append(version)

    async with db_pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT output, label, COUNT(*) as count
            FROM predictions
            WHERE model_id = $1 AND label != '' {version_filter}
            GROUP BY output, label
            ORDER BY count DESC
            LIMIT 100
        """, *params)

    return [{"predicted": r["output"], "actual": r["label"], "count": r["count"]} for r in rows]


@app.get("/experiments")
async def list_experiments():
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("SELECT * FROM experiments ORDER BY start_time DESC")
    return [dict(r) for r in rows]


@app.post("/experiments")
async def create_experiment(exp: ExperimentCreate):
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO experiments (name, model_id, version_a, version_b)
            VALUES ($1, $2, $3, $4)
            RETURNING *
        """, exp.name, exp.model_id, exp.version_a, exp.version_b)
    return dict(row)


@app.get("/experiments/{exp_id}/compare")
async def compare_experiment(exp_id: int):
    async with db_pool.acquire() as conn:
        exp = await conn.fetchrow("SELECT * FROM experiments WHERE id = $1", exp_id)
        if not exp:
            raise HTTPException(status_code=404, detail="Experiment not found")

        async def version_stats(ver: str):
            return await conn.fetchrow("""
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (WHERE output != label AND label != '') AS errors,
                    AVG(latency_ms) AS avg_latency,
                    percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_latency
                FROM predictions
                WHERE model_id = $1 AND version = $2
                  AND timestamp >= $3
            """, exp["model_id"], ver, exp["start_time"])

        stats_a = await version_stats(exp["version_a"])
        stats_b = await version_stats(exp["version_b"])

    def to_dict(stats, version):
        total = stats["total"] or 1
        return {
            "version": version,
            "total": stats["total"],
            "error_rate": round((stats["errors"] or 0) / total * 100, 2),
            "avg_latency": round(stats["avg_latency"] or 0, 2),
            "p95_latency": round(stats["p95_latency"] or 0, 2),
        }

    result_a = to_dict(stats_a, exp["version_a"])
    result_b = to_dict(stats_b, exp["version_b"])

    # Simple z-test on error rates
    import math
    n_a, n_b = stats_a["total"] or 1, stats_b["total"] or 1
    p_a = (stats_a["errors"] or 0) / n_a
    p_b = (stats_b["errors"] or 0) / n_b
    p_pool = ((stats_a["errors"] or 0) + (stats_b["errors"] or 0)) / (n_a + n_b)
    se = math.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b)) or 1e-9
    z = abs(p_a - p_b) / se
    # Approximate two-tailed p-value
    p_value = round(2 * (1 - min(0.9999, 0.5 * (1 + math.erf(z / math.sqrt(2))))), 4)

    return {
        "experiment": dict(exp),
        "version_a": result_a,
        "version_b": result_b,
        "p_value": p_value,
        "significant": p_value < 0.05,
    }


@app.post("/experiments/{exp_id}/winner")
async def declare_winner(exp_id: int, body: dict):
    winner = body.get("winner_version")
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            UPDATE experiments
            SET winner_version = $1, decided_at = NOW()
            WHERE id = $2
            RETURNING *
        """, winner, exp_id)
    if not row:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return dict(row)
