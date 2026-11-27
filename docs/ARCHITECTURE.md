# Cloud architecture

```mermaid
flowchart LR
  U[Operator / evaluator] -->|JWT| UI[Dashboard and Swagger UI]
  S[Metric producer / service] -->|API key| API[FastAPI REST API]
  UI -->|HTTPS REST| API
  API --> DET[Detector: threshold + consecutive samples]
  DET -->|metric + incident| DB[(SQLite volume / PostgreSQL in cloud)]
  DET --> ACT[Recovery adapter]
  ACT -->|scale_out command| CLOUD[Cloud autoscaling or Kubernetes API<br/>simulated in demo]
  ACT --> DB
  API --> LOG[Container logs / platform log service]
  API --> MET[Summary metrics endpoint]
```

## Components

1. **API and dashboard:** FastAPI container exposes metric ingestion, auth, incident queries, timeline, recovery-action history, summary, health, and OpenAPI.
2. **Authentication:** service API key protects metric ingest; signed JWT with operator role protects read/control endpoints. TLS should be terminated at the cloud ingress.
3. **Detector and recovery orchestration:** in-process rule engine distinguishes a lone spike from two sustained breaches, opens an incident, records events, and calls the action adapter. The demo adapter records a simulated replica increase and passing health check. Production can move this work to a durable queue and worker.
4. **Database/storage:** SQLite in a named Docker volume makes the demo portable. Use managed PostgreSQL for production or horizontal API scaling. Entities: `Metric`, `Incident`, `TimelineEvent`, `RecoveryAction`.
5. **Logs and measurements:** timestamped structured application logs; `/api/v1/metrics/summary` returns sample count, mean latency, open incident count, and threshold. Platform monitoring can scrape or export these values.
6. **Users and producers:** human operator uses dashboard/Swagger; an application service posts measurements with the service API key.

## Availability, safety, cost

The health endpoint and container health check support restart-on-failure behavior. A persistent volume protects demo state across container restarts. Consecutive-sample detection reduces unnecessary scale actions caused by transient spikes. The simulated action avoids cloud spend and accidental production changes. For higher availability, use multiple API replicas, managed PostgreSQL, a durable queue, worker retries with idempotency, and a real cloud autoscaling integration. A queue also isolates incoming metric traffic from slow cloud control-plane calls.
