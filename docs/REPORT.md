# P80 Final Project Report — Autonomous Cloud Incident Response System

## Abstract

This project demonstrates a containerized cloud-style incident response application. It collects service latency measurements, distinguishes isolated spikes from sustained incidents, records recovery events, and executes a predefined scale-out action. It provides authenticated APIs, persistent storage, application logs, a browser dashboard, and a load-test runner.

## Problem and objectives

Manual detection and remediation add response delay and can make brief noisy spikes trigger expensive recovery. The objective is to collect measurements, detect a sustained breach, execute a controlled recovery, and preserve a chronological audit trail.

## Architecture and data model

The FastAPI service handles dashboard, authentication, API requests, detector, and demo recovery adapter. SQLite persists four entities: Metric, Incident, TimelineEvent, and RecoveryAction. Service producers authenticate with an API key; operators use signed JWTs. See `ARCHITECTURE.md` for the component diagram and production evolution path.

## Controlled failure and recovery experiment

**Setup:** Start the container and submit latency values `120, 910, 1020 ms` for service `checkout`. **Expected:** 120 ms is accepted as normal; 910 ms alone does not create an incident; 1020 ms completes the two-sample breach, opens one high-severity incident, writes detection and recovery events, and records `scale_out` with simulated replicas `1 → 2` and a passing simulated health check. Then submit `130, 140 ms`; two healthy samples resolve the incident. Verify through incident, timeline, action, summary endpoints and container logs.

**Failure handling:** The controlled failure is an application metric failure, not a host crash. API errors are returned as HTTP status codes and logged. Docker restarts the API on process exit; the named volume retains state. The recovery action is recorded and simulated so a classroom demo never changes a real cloud fleet.

## Measurable project metrics

1. **Mean observed latency (ms)** across ingested `latency_ms` samples, returned by `/api/v1/metrics/summary`.
2. **Incident count / open incidents** from the incidents table and summary endpoint.
3. **Detection point:** incident opens on the second consecutive sample above 500 ms; isolated spikes do not open incidents.
4. **Request throughput and latency** captured at low, medium, high workloads by the load runner.

## Load test results

Run `python loadtest/run.py --base-url http://localhost:8000 --api-key demo-service-key`. It submits three workloads and writes raw per-level results to `loadtest/results.json`. Insert the generated values here after running in the final deployment environment; do not compare results across different machine/network tiers as if they were equivalent.

| Load level | Target rate | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | Errors |
|---|---:|---:|---:|---:|---:|---:|
| Low | 2 req/s | generated on run | generated on run | generated on run | generated on run | generated on run |
| Medium | 10 req/s | generated on run | generated on run | generated on run | generated on run | generated on run |
| High | 30 req/s | generated on run | generated on run | generated on run | generated on run | generated on run |

## Results and limitations

The rule detector demonstrates reduced false response to a single high sample, while still reacting to two consecutive breaches. The recovery timeline is persisted and inspectable. This implementation uses a single process and SQLite for portability; its in-process recovery is not durable across process loss, and its scale action is simulated. For production, use managed PostgreSQL, a queue with retries and idempotency, cloud IAM/workload identity, real metrics backend, alerting, secrets manager, rate limiting, and a real autoscaling adapter guarded by policy.

## Deployment and reproducibility

Build/run with `docker compose up --build`. The container exposes port 8000 and persists `/data`. Configure `JWT_SECRET`, `API_KEY`, and `DATABASE_URL`. GitHub Actions runs tests on pushes and pull requests. API examples and experiment steps are in `API.md` and `README.md`.

## Evidence to capture for submission

- Dashboard before and after the injected failure.
- Swagger execution of metric ingestion, incident list, timeline, and action history.
- Database evidence through the endpoints, showing metric samples, open/resolved status, events, and action result.
- Container logs showing metric ingestion and resolution.
- `loadtest/results.json` and target platform name / instance size / date of run.
