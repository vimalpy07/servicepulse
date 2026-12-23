# Deployment

ServicePulse is a single Python web process. It needs Python 3.11 or newer and the packages in `requirements.txt`. It does not need a database, environment secrets, or external network access at runtime (all frontend assets are bundled locally).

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

A `Procfile` is not included at this stage. When a hosting provider is chosen, its start command can be:

```text
python run.py
```

The platform supplies `PORT`; the app reads it.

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

## Health check

Use:

```text
GET /api/health
```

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
- Container and platform files (Dockerfile, Render/Railway configs) are intentionally out of scope for v1.0.0; these platforms are listed in the future vision only.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Cannot load service-usage.json` | Default directory is not writable or file is corrupt/invalid. | Make `data/` writable or fix the JSON file. |
| Port already in use | Another process uses the port. | Set another `PORT`. |
| App unreachable after deployment | Server bound to `127.0.0.1`. | Set `HOST=0.0.0.0`. |
| Data labeled "Local dataset" but you expected synthetic | File differs from generator output (for example edited values). | Delete the file to regenerate, or keep your custom dataset and its label. |
