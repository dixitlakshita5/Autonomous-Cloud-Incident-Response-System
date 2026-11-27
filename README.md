# Autonomous Cloud Incident Response System

A cloud-deployable incident response demo for project P80. It ingests service metrics, filters isolated spikes, detects sustained latency incidents, records an auditable timeline, and executes a predefined recovery action. The included recovery adapter simulates scaling a service from one to two replicas; replace it with an AWS Auto Scaling, Kubernetes, or other cloud adapter for a real environment.

## Quick start

Requirements: Docker Desktop / Docker Engine and Docker Compose.

```bash
cp .env.example .env
# Set JWT_SECRET and API_KEY to long random values before a public deployment
docker compose up --build
```

Open <http://localhost:8000> for the dashboard and <http://localhost:8000/docs> for interactive API documentation. SQLite is persisted in the `incident_data` Docker volume. For a platform that deploys directly from GitHub, choose **Deploy from GitHub → Dockerfile** (Render, Fly.io, Railway, or similar), set `DATABASE_URL`, `JWT_SECRET`, `API_KEY`, `OPERATOR_USERNAME`, `OPERATOR_PASSWORD`, and `DEMO_MODE=false`; mount persistent disk storage if using SQLite. For production or multiple replicas, use managed PostgreSQL and a durable queue.

Local demo defaults are `operator` / `incident-demo` and `demo-service-key`. On a hosted deployment, configure `JWT_SECRET`, `API_KEY`, `OPERATOR_USERNAME`, and `OPERATOR_PASSWORD` as host environment secrets, and set `DEMO_MODE=false`; then enter the configured operator credentials and metric API key in the dashboard. The service refuses to start in production mode with demo secrets.

## Deploy to Render

The repository includes `render.yaml` for a free Render Blueprint deployment. In Render, create a new Blueprint from this GitHub repository and deploy the `p80-incident-response` web service. Render generates the JWT secret, metric API key, and operator password. Copy those values from the service Environment page into the dashboard fields when using the hosted instance. The free service sleeps after idle time and its SQLite data is temporary; it can be reset on restart or deploy. Use a managed PostgreSQL database for data retention.

## Demonstration flow

1. Start Compose and open the dashboard.
2. Sign in using the demo operator credentials.
3. Click **Run controlled latency failure**. The first 120 ms sample is normal; 910 ms and 1020 ms samples breach the 500 ms threshold consecutively. One incident opens, `scale_out` is recorded, and the timeline shows detection and recovery.
4. Inspect `/api/v1/incidents`, `/api/v1/incidents/{id}/timeline`, and `/api/v1/actions` in Swagger UI. Check container logs for `metric_ingested` and incident events.
5. Click **Send healthy samples**. The incident resolves after two consecutive samples below threshold.

## API

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/v1/auth/token` | Public (demo login) | Issue operator JWT |
| POST | `/api/v1/metrics` | `X-API-Key` | Ingest metric, evaluate detector, trigger recovery |
| GET | `/api/v1/metrics` | Bearer JWT | Query recent metrics |
| GET | `/api/v1/metrics/summary` | Bearer JWT | Aggregate sample, latency, and incident metrics |
| GET | `/api/v1/incidents` | Bearer JWT | List/filter incidents |
| GET | `/api/v1/incidents/{id}/timeline` | Bearer JWT | Read chronological incident events |
| POST | `/api/v1/incidents/{id}/resolve` | Bearer JWT | Operator resolution with audit event |
| GET | `/api/v1/actions` | Bearer JWT | Inspect recovery action outcomes |
| GET | `/health` | Public | Liveness and database status |

Interactive OpenAPI docs are served at `/docs`; machine-readable schema at `/openapi.json`. The complete request examples are in [`docs/API.md`](docs/API.md).

## Detection and recovery design

The detector watches `latency_ms` per service. A single sample above 500 ms is treated as a transient spike; two consecutive samples above threshold open a high-severity incident. It runs recovery once when opening an incident. Two consecutive healthy samples resolve it. This small stateful rule is explainable and avoids reacting to one noisy sample. Production deployments should add a time window, cooldown, deduplication, queue-backed execution, and a cloud-native health check before taking real actions.

Recovery actions are idempotency candidates tied to incident IDs. The current `scale_out` adapter records the intended replica change and simulated health check in the database; it does not mutate a real cloud resource. This makes the controlled failure safe for a classroom demo while preserving the orchestration seam for a cloud SDK implementation.

## Data model and cloud architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). SQLite is selected for a zero-setup single-instance demonstration and is persisted on a Docker volume. PostgreSQL is recommended for production concurrency, backups, and managed cloud operation. The REST API is stateless apart from the database, so it can be containerized; real asynchronous cloud recovery should use a queue such as SQS, Pub/Sub, or RabbitMQ and a worker service.

## Metrics and evaluation

The service exposes measurable project metrics through `/api/v1/metrics/summary`: total samples, average latency, open incidents, and configured threshold. The load runner measures request latency and throughput at low, medium, and high rates; see [`loadtest/README.md`](loadtest/README.md). Results must be generated on the target machine with the included command because absolute throughput depends on CPU, network, and deployment tier. Save the generated `loadtest/results.json` and screenshot the dashboard / Swagger views for the submission.

## CI and tests

GitHub Actions runs the API tests for pushes and pull requests. Run locally with `pip install -r requirements.txt && pytest -q`. See [`docs/REPORT.md`](docs/REPORT.md) for the project report template, controlled failure evidence, and evaluation discussion.
