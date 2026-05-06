from fastapi.testclient import TestClient
from apps.vesta import engine_vesta_app as vesta

client = TestClient(vesta.app)


def _extract_path(route_str: str) -> str:
    # route_str like '/vesta/jobs/{job_id} (GET)'
    return route_str.split()[0]


def test_capabilities_routes_exist():
    resp = client.get("/vesta/capabilities")
    assert resp.status_code == 200
    body = resp.json()
    routes = body.get("routes", [])
    assert routes
    paths = ["/" + r.strip().split()[0].lstrip("/") for r in routes]
    # check each path base exists in app router
    existing = {r.path for r in vesta.app.routes}
    for p in paths:
        # consider parameterized routes; check startswith
        assert any(r.startswith(p.split("{")[0]) for r in existing), f"Route {p} not found in app"
