# ModelPulse ⚡

**A production model observability platform** — instrument any ML model with 3 lines of code, then monitor prediction drift, latency percentiles, error rates, and A/B experiment results in real time.

![CI](https://github.com/yourusername/modelpulse/actions/workflows/ci.yml/badge.svg)

---

## What it does

| Feature | Description |
|---|---|
| **SDK** | Pip-installable. Wraps model calls, hashes inputs, ships telemetry to Redis Streams |
| **Ingest API** | FastAPI service that receives telemetry via HTTP or Redis directly |
| **Drift Detection** | PSI-based distribution shift detection on a rolling window, with configurable thresholds |
| **Alerting** | Slack webhook + email alerts with 30-minute cooldown |
| **A/B Experiments** | Register model version comparisons, view side-by-side metrics + z-test significance |
| **Dashboard** | React + Recharts live dashboard — latency p50/p95/p99, drift history, confusion matrix |
| **Demo Mode** | One flag seeds 7 days of synthetic data with drift injected at day 4 |

---

## Architecture

```
Your Model
    │  modelp.log(input, output, label)
    ▼
[SDK] ──xadd──► [Redis Streams: predictions]
                        │
                   xreadgroup
                        │
                        ▼
               [Consumer Worker]
               ├── insert → TimescaleDB (hypertable)
               ├── compute PSI every 50 events
               ├── write drift_scores
               └── fire Slack/email alert if PSI > 0.2
                        │
               [FastAPI Ingest API]
               ├── GET /metrics/{model_id}   → latency, drift
               ├── GET /confusion/{model_id} → confusion matrix
               ├── GET /experiments          → A/B experiments
               └── POST /experiments/{id}/winner
                        │
               [React Dashboard]  ← live polling every 15s
```

**Stack:** Python · FastAPI · Redis Streams · TimescaleDB · React · Recharts · Docker · pytest

---

## Quickstart

### Option A — Demo Mode (recommended first run)

```bash
git clone https://github.com/yourusername/modelpulse.git
cd modelpulse
make demo
```

Opens at **http://localhost:3000** with 7 days of pre-seeded data including a drift event.

### Option B — Live Mode

```bash
cp .env.example .env
make dev
```

Then instrument your model:

```bash
pip install -e ./sdk
```

```python
import modelp

modelp.init(model_id="my-classifier", version="v1.2")

# Wrap your existing prediction call
prediction = my_model.predict(input_data)
modelp.log(
    input=input_data,
    output=prediction,
    label=ground_truth,   # optional
    latency_ms=42.5,
    confidence=0.91,
)
```

---

## Services

| Service | Port | Description |
|---|---|---|
| Dashboard | 3000 | React UI |
| Ingest API | 8000 | FastAPI + Swagger at `/docs` |
| TimescaleDB | 5432 | Time-series storage |
| Redis | 6379 | Stream broker |

---

## Configuration

Copy `.env.example` to `.env` and set:

```env
DEMO_MODE=false             # true = seed synthetic data
DRIFT_THRESHOLD=0.2         # PSI threshold for alerts
DRIFT_WINDOW_MINUTES=60     # Rolling window for drift computation
ALERT_CHANNEL=slack         # log | slack | email | both
SLACK_WEBHOOK_URL=https://hooks.slack.com/...
```

---

## Running Tests

```bash
make test
```

Tests cover:
- SDK: input hashing, graceful Redis failure, payload structure
- Consumer: PSI computation with injected drift scenarios
- Ingest: schema validation, endpoint contracts

---

## Project Structure

```
modelpulse/
├── sdk/               # pip-installable Python SDK
│   ├── modelp/        # SDK package
│   └── demo_producer.py
├── ingest/            # FastAPI ingest API
├── consumer/          # Stream consumer + drift detection + alerting
├── dashboard/         # React dashboard (Vite + Recharts)
├── infra/             # TimescaleDB init SQL
├── docs/              # Architecture Decision Records
│   └── ADR-001-redis-streams-vs-kafka.md
├── docker-compose.yml
├── Makefile
└── .env.example
```

---

## Architecture Decisions

See [`docs/ADR-001-redis-streams-vs-kafka.md`](docs/ADR-001-redis-streams-vs-kafka.md) for the documented tradeoff between Redis Streams and Apache Kafka, including the migration path when throughput demands it.

---

## Roadmap

- [ ] gRPC ingest endpoint for lower-latency SDK
- [ ] Kafka/Redpanda migration (see ADR-001)
- [ ] LLM response quality monitoring (BLEU, BERTScore)
- [ ] Multi-tenant support with API key auth
- [ ] Helm chart for Kubernetes deployment

---

## License

MIT
