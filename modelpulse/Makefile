.PHONY: demo dev test build down logs seed

## Start the full stack in demo mode (pre-seeded data)
demo:
	cp -n .env.example .env || true
	DEMO_MODE=true docker compose up --build

## Start in development mode (no pre-seeded data)
dev:
	cp -n .env.example .env || true
	docker compose up --build

## Seed demo data into a running stack
seed:
	docker compose exec -T ingest python /app/../sdk/demo_producer.py --redis-url redis://redis:6379

## Run all tests
test:
	pip install redis asyncpg pytest httpx fastapi pydantic --quiet
	pytest sdk/tests/ consumer/tests/ ingest/tests/ -v

## Build all Docker images
build:
	docker compose build

## Stop and remove all containers + volumes
down:
	docker compose down -v

## Tail all logs
logs:
	docker compose logs -f

## Open a shell in the ingest container
shell-ingest:
	docker compose exec ingest bash

## Open a psql shell
psql:
	docker compose exec timescaledb psql -U modelpulse -d modelpulse
