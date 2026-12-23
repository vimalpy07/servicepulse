# Roadmap

This roadmap describes direction only. Everything under "Future vision" is **planned and not implemented** in v1.0.0.

## v1.0.0 — current release

- FastAPI backend and interactive responsive dashboard.
- Deterministic synthetic dataset generator (standard library only).
- Automatic generation when the default dataset is missing; no silent overwrites.
- Data validation, cleaning, and quality reporting.
- Request, error, latency, cost, coverage, and degradation analytics.
- Automated tests, documentation, and security verification.

## Near-term maintenance (not scheduled)

- Calibrate degradation thresholds with real operational feedback.
- Add optional pagination or server-side aggregation if datasets grow large.
- Add project license selection.
- Add a deployment configuration when a hosting target is chosen.

## Future vision (documentation only — not implemented)

ServicePulse aims to become cloud-agnostic. It could collect metrics and cost data from many sources while keeping the same dashboard and analytics layer. No integration code, SDKs, credentials, collectors, or network calls for these targets exist today.

### Cloud platforms

- AWS (for example CloudWatch, Cost Explorer, ALB, Lambda metrics)
- Azure (for example Azure Monitor, Cost Management)
- Google Cloud (for example Cloud Monitoring, Billing export)
- Oracle Cloud (OCI Monitoring and Cost Analysis)
- DigitalOcean (monitoring and billing)
- Firebase (hosting and usage metrics)
- Cloudflare (analytics and Workers metrics)

### Hosting and deployment platforms

- Vercel
- Render
- Railway

### Containers and orchestration

- Docker
- Kubernetes

### Observability and telemetry

- Prometheus
- OpenTelemetry

### Other sources

- On-premises infrastructure
- Custom APIs
- Webhooks for alerts and data pushes

### Capabilities that would need design first

- Read-only connectors with clear credentials management.
- A normalized internal metric schema shared across providers.
- Incremental ingestion and persistence instead of one in-memory snapshot.
- Per-provider cost normalization and currency handling.
- Connector health, rate limiting, and retry policies.
- Authentication and role-based access if the tool becomes multi-user.

These items are intentionally out of scope for v1.0.0.
