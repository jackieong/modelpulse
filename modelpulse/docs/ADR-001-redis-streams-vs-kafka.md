# ADR-001: Redis Streams over Apache Kafka for v1 Event Pipeline

**Date:** 2025-06-01  
**Status:** Accepted  
**Deciders:** Solo founder

---

## Context

ModelPulse requires a real-time event pipeline to transport prediction telemetry from the ingest API to the consumer worker. Two primary candidates were evaluated: Apache Kafka and Redis Streams.

## Decision

We use **Redis Streams** for v1.

## Rationale

### Why not Kafka for v1?

| Factor | Kafka | Redis Streams |
|---|---|---|
| Infrastructure overhead | 3–4 containers (broker + ZooKeeper/KRaft) | 0 extra containers (Redis already required) |
| Setup time | ~2–4 hours of config | ~15 minutes |
| Ops complexity | Partition management, consumer group offsets, topic config | Single `XADD` / `XREADGROUP` API |
| Throughput ceiling | Millions of events/sec | Tens of thousands/sec per node |
| Disk-native durability | Yes | Memory-first (AOF/RDB for persistence) |
| Resume signal value | High | Neutral |

For a v1 serving < 50 instrumented models with bursts of ~10K events/hour, Redis Streams is
operationally indistinguishable from Kafka in observable behavior. The consumer drains the stream
into TimescaleDB aggressively, so the memory-first nature of Redis is not a durability risk.

### Why Redis Streams is sufficient

- **Consumer groups** with `XREADGROUP` + `XACK` give exactly-once processing semantics per group.
- **Pending Entries List (PEL)** + dead-letter sweep covers failure recovery without additional infrastructure.
- **Redis is already in the stack** for caching; no new operational surface area.

## Migration Path to Kafka (when warranted)

The trigger to migrate is **sustained throughput > 50K events/hour** or **> 200 models** with SLA requirements for event replay.

Migration steps:
1. Replace `redis.xadd()` in the SDK and ingest API with a Kafka producer (`confluent-kafka-python`).
2. Replace `redis.xreadgroup()` in the consumer with a Kafka consumer group.
3. The TimescaleDB storage layer and drift logic are **unchanged** — they are stream-agnostic.
4. Consider **Redpanda** (Kafka-compatible, C++, no ZooKeeper) as the broker for simplified ops.

Estimated migration effort: **2–3 days** with no application logic changes.

## Consequences

- ✅ Faster time to working demo
- ✅ Zero additional infrastructure
- ✅ Lower cognitive overhead for contributors
- ⚠️ Must monitor Redis memory usage as prediction volume grows
- ⚠️ Long-term event replay (>24h) requires TimescaleDB, not the stream
