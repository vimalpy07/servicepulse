from pathlib import Path
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Literal

from fastapi import FastAPI, HTTPException, Query

from .analytics import BOUNDS, dashboard
from .data_loader import START, END, SERVICES, load, parse_date

app = FastAPI(title="ServicePulse", version="1.0.0", docs_url=None)
rows, quality = load()
Service = Literal[*SERVICES]


STATIC = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(STATIC / "index.html")


@app.get("/docs", include_in_schema=False)
def docs():
    base = "/static/vendor/swagger"
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="ServicePulse - Swagger UI",
        swagger_js_url=f"{base}/swagger-ui-bundle.js",
        swagger_css_url=f"{base}/swagger-ui.css",
        swagger_favicon_url="data:,",
        swagger_ui_parameters={"validatorUrl": None},
    )


@app.get("/api/health")
def health():
    return {"status": "ok", "source": quality["source"], "synthetic": quality["synthetic"]}


@app.get("/api/services")
def services():
    return {"services": SERVICES, "available_range": BOUNDS}


@app.get("/api/data-quality")
def data_quality():
    return quality


@app.get("/api/dashboard")
def get_dashboard(service: Service | None = None,
                  start_date: str | None = Query(None, description="Inclusive YYYY-MM-DD"),
                  end_date: str | None = Query(None, description="Inclusive YYYY-MM-DD")):
    try:
        start = parse_date(start_date) if start_date is not None else START
        end = parse_date(end_date) if end_date is not None else END
    except ValueError as exc:
        raise HTTPException(422, "Use valid calendar dates in YYYY-MM-DD format") from exc
    if start_date is None:
        start = min(start, end)
    if end_date is None:
        end = max(start, end)
    if start > end:
        raise HTTPException(422, "start_date must not exceed end_date")
    return dashboard(rows, service, start, end)



