# Load and scalability experiment

The included Python runner drives three request start rates against metric ingestion: low 2 req/s, medium 10 req/s, and high 30 req/s. Default run is 10 seconds per level (~420 total requests). It reports measured throughput, p50/p95 request latency, and errors, then writes raw results to `loadtest/results.json`.

```bash
python loadtest/run.py --base-url http://localhost:8000 --api-key demo-service-key
```

Run after starting the service. For a deployment evaluation, capture target region/instance size, test client location, date, and whether TLS is enabled. These measurements reflect the tested deployment only; they are not cloud-provider benchmarks. Metric name `load_ms` avoids triggering the incident detector during load generation.
