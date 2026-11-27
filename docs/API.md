# API guide

Base URL: `http://localhost:8000`. Interactive Swagger: `/docs`.

## Authenticate an operator

```bash
curl -s http://localhost:8000/api/v1/auth/token -H 'Content-Type: application/json' -d '{"username":"operator","password":"incident-demo"}'
```

Use returned `access_token` as `Authorization: Bearer <token>` for operator routes.

## Submit a metric

```bash
curl -s http://localhost:8000/api/v1/metrics -H 'Content-Type: application/json' -H 'X-API-Key: demo-service-key' -d '{"service":"checkout","name":"latency_ms","value":910}'
```

Metric fields: service (string), name (string), value (number), optional recorded_at (ISO-8601). Two consecutive `latency_ms` values over 500 open an incident.

## Read incidents and timeline

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/incidents
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/incidents/1/timeline
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/actions
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/metrics/summary
```

Operator endpoints also include `GET /api/v1/metrics?service=checkout&limit=100` and `POST /api/v1/incidents/{id}/resolve`. An unknown incident returns 404; missing/invalid credentials return 401.
