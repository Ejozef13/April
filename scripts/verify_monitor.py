"""Run inside the lab container on the shared loopback interface."""

import json
import time

import httpx


def counter():
    data = (
        httpx.get(
            "http://127.0.0.1:9095/api/v1/query",
            params={"query": "sum(april_requests_total)"},
        )
        .raise_for_status()
        .json()["data"]["result"]
    )
    return float(data[0]["value"][1]) if data else 0


def validate():
    dashboard = (
        httpx.get("http://127.0.0.1:3095/api/dashboards/uid/april-local")
        .raise_for_status()
        .json()["dashboard"]
    )
    before = counter()
    for route, q in [
        ("search", "claims intake"),
        ("search", "lunar gravity"),
        ("ask", "what time is it"),
    ]:
        response = httpx.post(
            "http://127.0.0.1:8876/api/" + route,
            headers={"X-April-Client": "local"},
            json={"query": q},
        )
        response.raise_for_status()
        if route == "search":
            assert bool(response.json()["sources"]) == (q == "claims intake")
        else:
            assert response.json()["answer"].startswith("It is")
    time.sleep(4)
    after = counter()
    assert after - before >= 3
    print(
        json.dumps(
            {
                "dashboard": dashboard["title"],
                "panels": len(dashboard["panels"]),
                "before": before,
                "after": after,
            }
        )
    )


if __name__ == "__main__":
    validate()
