import pytest

from test_api import get


def test_dashboard_html():
    response = get("/")
    assert response.headers["content-type"].startswith("text/html")
    for asset in ("styles.css", "dashboard.js", "vendor/chart.umd.min.js"):
        assert f'"/static/{asset}"' in response.text
    assert '<main' in response.text


@pytest.mark.parametrize("asset,marker", [
    ("styles.css", "--teal"),
    ("dashboard.js", "URLSearchParams"),
    ("vendor/chart.umd.min.js", "Chart.js v4.4.9"),
    ("vendor/Chart.js-LICENSE", "MIT License"),
])
def test_assets(asset, marker):
    response = get("/static/" + asset)
    assert response.status_code == 200
    assert marker in response.text


def test_local_docs():
    docs = get("/docs")
    assert docs.status_code == 200
    for name in ("swagger-ui.css", "swagger-ui-bundle.js"):
        path = "/static/vendor/swagger/" + name
        assert path in docs.text
        assert get(path).status_code == 200
    assert "/api/dashboard" in get("/openapi.json").json()["paths"]
