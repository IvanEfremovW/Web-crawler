import asyncio
from dataclasses import dataclass

import pytest

import telegram_crawler.api.app as app_module
from telegram_crawler.models.post import TGPost


@dataclass
class FakeClient:
    connected: bool = False
    disconnected: bool = False

    async def connect(self) -> None:
        self.connected = True

    async def disconnect(self) -> None:
        self.disconnected = True


@pytest.fixture(autouse=True)
def clear_jobs() -> None:
    app_module._jobs.clear()


def test_search_missing_env(monkeypatch) -> None:
    monkeypatch.setattr(app_module.os, "getenv", lambda name: None)

    with pytest.raises(app_module.HTTPException) as exc_info:
        asyncio.run(
            app_module.start_search(app_module.SearchRequest(university="spbgu"))
        )

    assert exc_info.value.status_code == 500


def test_job_lifecycle(monkeypatch) -> None:
    monkeypatch.setattr(app_module.os, "getenv", lambda name: "value")

    task_box: dict[str, object] = {}

    async def fake_run_search(job_id: str, req: object) -> None:
        job = app_module._jobs[job_id]
        job["status"] = "done"
        job["progress"] = "Готово"
        job["percent"] = 100
        job["result"] = {"results": [{"university": req.university, "posts": []}]}

    def fake_create_task(coro: object) -> object:
        task_box["coro"] = coro
        return object()

    monkeypatch.setattr(app_module, "_run_search", fake_run_search)
    monkeypatch.setattr(app_module.asyncio, "create_task", fake_create_task)

    response = asyncio.run(
        app_module.start_search(app_module.SearchRequest(university="spbgu"))
    )

    assert response.status == "pending"
    assert response.progress == "Создана задача"
    assert response.job_id in app_module._jobs

    asyncio.run(task_box["coro"])

    status = asyncio.run(app_module.get_job_status(response.job_id))
    assert status.status == "done"
    assert status.percent == 100

    result = asyncio.run(app_module.get_job_results(response.job_id))
    assert result == {"results": [{"university": "spbgu", "posts": []}]}


def test_cancel_running_job() -> None:
    app_module._jobs["job-1"] = {
        "status": "running",
        "progress": "В работе",
        "percent": 50,
        "result": None,
        "error": None,
        "cancelled": False,
    }

    response = asyncio.run(app_module.cancel_job("job-1"))

    assert response == {"ok": True}
    assert app_module._jobs["job-1"]["status"] == "error"
    assert app_module._jobs["job-1"]["progress"] == "Отменено"
    assert app_module._jobs["job-1"]["error"] == "Отменено пользователем"


def test_run_search_success(monkeypatch) -> None:
    fake_client = FakeClient()

    async def fake_find_city_channels(
        client: object, city: str, count: int, min_members: int
    ) -> list[int]:
        return [101, 202] if city == "Санкт-Петербург" else [303]

    async def fake_search_mentions(
        client: object,
        channel_id: int,
        university: str,
        max_posts: int,
        date_from_ts: int,
        date_to_ts: int,
    ) -> list[TGPost]:
        if channel_id == 202:
            return []
        return [
            TGPost(
                id=channel_id,
                channel_id=channel_id,
                date=1_700_000_000,
                text=f"{university} mention",
                views=0,
                forwards=0,
                url=f"https://t.me/{channel_id}/{channel_id}",
                matched_query=university,
                channel_username="",
            )
        ]

    monkeypatch.setattr(app_module, "make_client", lambda: fake_client)
    monkeypatch.setattr(app_module, "find_city_channels", fake_find_city_channels)
    monkeypatch.setattr(app_module, "search_mentions", fake_search_mentions)

    app_module._jobs["job-2"] = {
        "status": "pending",
        "progress": "Создана задача",
        "percent": 0,
        "result": None,
        "error": None,
        "cancelled": False,
    }

    req = app_module.SearchRequest(
        university="all",
        city="auto",
        count=10,
        min_members=1,
        channel_count=5,
        date_from="2026-04-01",
        date_to="2026-04-19",
    )

    asyncio.run(app_module._run_search("job-2", req))

    job = app_module._jobs["job-2"]
    assert fake_client.connected is True
    assert fake_client.disconnected is True
    assert job["status"] == "done"
    assert job["percent"] == 100
    assert job["result"]["results"][0]["university"] == "spbgu"
    assert job["result"]["results"][1]["university"] == "mgu"


def test_job_lookup_errors() -> None:
    with pytest.raises(app_module.HTTPException) as status_error:
        asyncio.run(app_module.get_job_status("missing"))

    with pytest.raises(app_module.HTTPException) as results_error:
        asyncio.run(app_module.get_job_results("missing"))

    app_module._jobs["job-3"] = {
        "status": "running",
        "progress": "В работе",
        "percent": 10,
        "result": None,
        "error": None,
        "cancelled": False,
    }

    with pytest.raises(app_module.HTTPException) as not_ready_error:
        asyncio.run(app_module.get_job_results("job-3"))

    assert status_error.value.status_code == 404
    assert results_error.value.status_code == 404
    assert not_ready_error.value.status_code == 409


def test_root_and_favicon() -> None:
    payload = asyncio.run(app_module.root())
    icon_response = asyncio.run(app_module.favicon())

    assert payload["status"] == "ok"
    assert payload["docs"] == "/docs"
    assert icon_response.status_code == 204


def test_export_report_alias() -> None:
    app_module._jobs["job-export"] = {
        "status": "done",
        "progress": "Готово",
        "percent": 100,
        "result": {"results": [{"university": "spbgu", "posts": []}]},
        "error": None,
        "cancelled": False,
    }

    payload = asyncio.run(app_module.export_job_report("job-export"))

    assert payload == {"results": [{"university": "spbgu", "posts": []}]}
