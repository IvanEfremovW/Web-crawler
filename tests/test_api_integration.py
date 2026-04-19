import asyncio

from fastapi.testclient import TestClient

import telegram_crawler.api.app as app_module


client = TestClient(app_module.app)


def setup_function() -> None:
    app_module._jobs.clear()


def test_root_http_ok() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_favicon_http_no_content() -> None:
    response = client.get("/favicon.ico")

    assert response.status_code == 204


def test_search_http_missing_env(monkeypatch) -> None:
    monkeypatch.setattr(app_module.os, "getenv", lambda name: None)

    response = client.post(
        "/search",
        json={
            "university": "spbgu",
            "city": "auto",
            "count": 10,
            "min_members": 100,
            "channel_count": 5,
            "date_from": None,
            "date_to": None,
        },
    )

    assert response.status_code == 500
    assert "not set in .env" in response.json()["detail"]


def test_search_http_contract(monkeypatch) -> None:
    monkeypatch.setattr(app_module.os, "getenv", lambda name: "value")

    def fake_create_task(coro: object) -> object:
        if asyncio.iscoroutine(coro):
            coro.close()
        return object()

    monkeypatch.setattr(app_module.asyncio, "create_task", fake_create_task)

    response = client.post(
        "/search",
        json={
            "university": "spbgu",
            "city": "auto",
            "count": 10,
            "min_members": 100,
            "channel_count": 5,
            "date_from": None,
            "date_to": None,
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert set(payload.keys()) == {"job_id", "status", "progress", "percent", "error"}
    assert payload["status"] == "pending"
    assert isinstance(payload["job_id"], str)
