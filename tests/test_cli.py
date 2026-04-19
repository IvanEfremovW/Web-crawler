import asyncio
import sys
from types import ModuleType, SimpleNamespace

import pytest

import telegram_crawler.cli as cli_module
from telegram_crawler.models.post import TGPost


@pytest.mark.parametrize("missing_var", ["TG_API_ID", "TG_API_HASH", "TG_SESSION"])
def test_check_env_exits_without_credentials(monkeypatch, capsys, missing_var) -> None:
    monkeypatch.setattr(cli_module, "load_dotenv", lambda: None)
    monkeypatch.setattr(
        cli_module.os,
        "getenv",
        lambda name: None if name == missing_var else "value",
    )

    with pytest.raises(SystemExit) as exc_info:
        cli_module._check_env()

    captured = capsys.readouterr()
    assert exc_info.value.code == 1
    assert missing_var in captured.err


def test_do_search_prints_json_and_disconnects(monkeypatch, capsys) -> None:
    class FakeClient:
        def __init__(self) -> None:
            self.connected = False
            self.disconnected = False

        async def connect(self) -> None:
            self.connected = True

        async def disconnect(self) -> None:
            self.disconnected = True

    async def fake_find_city_channels(client, city, count):
        return [11]

    async def fake_search_mentions(client, cid, uni, max_posts):
        return [
            TGPost(
                id=1,
                channel_id=cid,
                date=1_700_000_000,
                text=f"{uni} mention",
                views=1,
                forwards=0,
                url="https://t.me/test/1",
                matched_query=uni,
                channel_username="test",
            )
        ]

    monkeypatch.setattr(cli_module, "load_dotenv", lambda: None)
    monkeypatch.setattr(cli_module.os, "getenv", lambda name: "value")
    fake_client = FakeClient()

    monkeypatch.setattr(cli_module, "make_client", lambda: fake_client)
    monkeypatch.setattr(cli_module, "find_city_channels", fake_find_city_channels)
    monkeypatch.setattr(cli_module, "search_mentions", fake_search_mentions)

    args = SimpleNamespace(
        all=False,
        university="spbgu",
        city="",
        channels=1,
        count=1,
        output=None,
    )

    asyncio.run(cli_module._do_search(args))

    output = capsys.readouterr().out
    assert "[SPBGU] Ищем каналы" in output
    assert '"total_posts": 1' in output
    assert fake_client.connected is True
    assert fake_client.disconnected is True


def test_do_auth_missing_env(monkeypatch) -> None:
    monkeypatch.setattr(cli_module, "load_dotenv", lambda: None)
    monkeypatch.setattr(cli_module.os, "getenv", lambda name: None)

    with pytest.raises(SystemExit) as exc_info:
        asyncio.run(cli_module._do_auth())

    assert exc_info.value.code == 1


def test_do_auth_prints_session(monkeypatch, capsys) -> None:
    fake_telethon = ModuleType("telethon")
    fake_telethon.__path__ = []
    fake_sessions = ModuleType("telethon.sessions")

    class DummyStringSession:
        def __init__(self) -> None:
            pass

    class DummyTelegramClient:
        def __init__(self, session, api_id, api_hash) -> None:
            self.session = SimpleNamespace(save=lambda: "saved-session")

        async def start(self) -> None:
            return None

        async def disconnect(self) -> None:
            return None

    fake_telethon.TelegramClient = DummyTelegramClient
    fake_sessions.StringSession = DummyStringSession

    monkeypatch.setitem(sys.modules, "telethon", fake_telethon)
    monkeypatch.setitem(sys.modules, "telethon.sessions", fake_sessions)
    monkeypatch.setattr(cli_module, "load_dotenv", lambda: None)
    monkeypatch.setattr(
        cli_module.os,
        "getenv",
        lambda name: "123" if name == "TG_API_ID" else "value",
    )

    asyncio.run(cli_module._do_auth())

    output = capsys.readouterr().out
    assert "Авторизация успешна!" in output
    assert "TG_SESSION=saved-session" in output


def test_cmd_serve_import_error(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "uvicorn", None)

    with pytest.raises(SystemExit) as exc_info:
        cli_module.cmd_serve(SimpleNamespace(host="0.0.0.0", port=8000, reload=False))

    assert exc_info.value.code == 1


def test_main_dispatches_search(monkeypatch) -> None:
    captured: dict[str, object] = {}

    async def fake_do_search(args) -> None:
        captured["args"] = args

    monkeypatch.setattr(cli_module, "_do_search", fake_do_search)
    monkeypatch.setattr(
        sys,
        "argv",
        ["tg-crawler", "search", "--university", "spbgu"],
    )

    cli_module.main()

    assert captured["args"].university == "spbgu"


def test_main_dispatches_serve(monkeypatch) -> None:
    captured: dict[str, object] = {}
    fake_uvicorn = ModuleType("uvicorn")

    def fake_run(app, host, port, reload):
        captured["run"] = (app, host, port, reload)

    fake_uvicorn.run = fake_run

    monkeypatch.setitem(sys.modules, "uvicorn", fake_uvicorn)
    monkeypatch.setattr(
        sys,
        "argv",
        ["tg-crawler", "serve", "--host", "127.0.0.1", "--port", "9000", "--reload"],
    )

    cli_module.main()

    assert captured["run"] == (
        "telegram_crawler.api.app:app",
        "127.0.0.1",
        9000,
        True,
    )
