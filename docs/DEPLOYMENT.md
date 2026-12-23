# Deployment

ServicePulse is a single Python web process. It needs Python 3.11 or newer and the packages in `requirements.txt`. It does not need a database, environment secrets, or external network access at runtime (all frontend assets are bundled locally).

## Current deployment: Render

ServicePulse v1.0.0 is live on a Render Free Web Service.

- Live demo: <https://servicepulse-ibgs.onrender.com>
- API documentation: <https://servicepulse-ibgs.onrender.com/docs>
- Source: <https://github.com/vimalpy07/servicepulse>
- Release: <https://github.com/vimalpy07/servicepulse/releases/tag/v1.0.0>

### Render configuration

| Setting | Value |
|---|---|
| Platform | Render Web Service, Free plan, native Python runtime |
| Repository | `https://github.com/vimalpy07/servicepulse` |
| Branch | `main` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Environment variables | `PYTHON_VERSION=3.11.9` (Render supplies `PORT`) |
| Health check path | `/api/health` |
| Database, secrets, config files | None; no `render.yaml`, Dockerfile, or Procfile is needed |

### Free-tier behavior and limits

- The Free plan provides 0.1 CPU and 512 MB RAM.
- Render spins a free web service down after 15 minutes without inbound traffic. The next request wakes it, which can take about one minute.
- The local filesystem is temporary. Files are lost on sleep, restart, or redeploy. At each start, ServicePulse generates `data/service-usage.json` again from the fixed synthetic seed. No data is lost because the dataset is deterministic.
- The workspace includes 750 free instance hours per month. Spun-down services use no instance hours. If the hours run out, free web services are suspended until the next month.
- The Free plan has no persistent disk. A free rollback can return only to one of the two most recent previous deploys.

### Verified live results (2026-12-23)

| Check | Result |
|---|---|
| `GET /api/health` | HTTP 200; `{"status":"ok","source":"synthetic","synthetic":true}` |
| `GET /api/dashboard` (default range) | HTTP 200; 240 observations, 8 services, 30 days; 450,962 requests; 1,984 errors; 0.440% weighted error rate; $101.51 simulated cost; 100% coverage; 2 degradation insights for `search` |
| `GET /api/dashboard?service=search&start_date=2026-10-01&end_date=2026-10-30` | HTTP 200; 88,214 requests; 408 errors; 0.463% weighted error rate; $15.85 simulated cost |
| `GET /api/data-quality` | HTTP 200; 240 raw records, 240 accepted, 0 quarantined; `synthetic` true |
| Invalid service and reversed date range | HTTP 422 for both requests |
| `GET /`, `/docs`, `/openapi.json`, bundled Chart.js and Swagger UI files | HTTP 200 from the public HTTPS URL |
| Dashboard in headless Chrome | Page loaded with title `ServicePulse · Operations overview` |

These checks ran against the public HTTPS URL. Interactive browser checks for filters, reset, service investigation, and mobile layout were not repeated against the live URL.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `HOST` | `127.0.0.1` | Network address the server listens on. Use `0.0.0.0` in a container or hosted environment. |
| `PORT` | `8000` | TCP port the server listens on. Hosting platforms usually set this automatically. |

## Start commands

### Local development

```sh
python run.py
```

Open <http://127.0.0.1:8000/> and <http://127.0.0.1:8000/docs>.

### Production-style command (Linux/macOS or container)

```sh
HOST=0.0.0.0 PORT=8000 python run.py
```

Equivalent direct Uvicorn command:

```sh
python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

### Windows PowerShell

```powershell
$env:HOST = "0.0.0.0"; $env:PORT = "8000"; python run.py
```

On Render, use the direct Uvicorn start command shown above:

```sh
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Render supplies `PORT`. No `Procfile`, Dockerfile, or `render.yaml` is needed for the current deployment.

## Dataset behavior in deployment

- On startup, the app loads `data/service-usage.json`.
- If the default file is missing, `app/synthetic.py` writes it automatically. This works on a read-write filesystem and creates `data/` if needed.
- Existing dataset files are never overwritten.
- To use your own authorized dataset, include or mount it at `data/service-usage.json` before startup. Only deploy data you are allowed to use and share.
- On read-only filesystems the automatic write fails with a clear startup error. Mount a writable `data/` directory or pre-generate the file in an image build step:

```sh
python -m app.synthetic
```

- The generated file is untracked by Git and should not be baked into the public repository.
- On Render, the filesystem is temporary. Each cold start, restart, or redeploy creates `data/service-usage.json` again with the same 240 synthetic records.

## Health check

Use:

```text
GET /api/health
```

The live Render health check path is `/api/health`. Verified on 2026-12-23: <https://servicepulse-ibgs.onrender.com/api/health>.

Sample response:

```json
{"status":"ok","source":"synthetic","synthetic":true}
```

`source` is `"synthetic"` for generated data and `"local dataset"` for a different file at the default path.

## Production considerations

- Run behind a reverse proxy (for example Nginx, Caddy, or a platform load balancer) that provides HTTPS. The app does not include TLS handling.
- Run one process per instance. The app holds the dataset in memory and has no shared session state.
- No persistent storage, authentication, rate limiting, or CORS configuration is included. The API is read-only.
- Static assets and Swagger UI are served locally, so the dashboard needs no external CDN access.
- The current Render deployment needs no repository config file. The service is configured in the Render dashboard. Docker and other container platforms remain out of scope for v1.0.0.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Cannot load service-usage.json` | Default directory is not writable or file is corrupt/invalid. | Make `data/` writable or fix the JSON file. |
| Port already in use | Another process uses the port. | Set another `PORT`. |
| App unreachable after deployment | Server bound to `127.0.0.1`. | Set `HOST=0.0.0.0`. |
| Data labeled "Local dataset" but you expected synthetic | File differs from generator output (for example edited values). | Delete the file to regenerate, or keep your custom dataset and its label. |
