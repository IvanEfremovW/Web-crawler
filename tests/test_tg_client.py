import telegram_crawler.core.tg_client as tg_client_module


def test_make_client_uses_env(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class DummySession:
        def __init__(self, session: str) -> None:
            captured["session"] = session

    class DummyTelegramClient:
        def __init__(self, session, api_id, api_hash):
            captured["client_args"] = (session, api_id, api_hash)

    monkeypatch.setenv("TG_API_ID", "12345")
    monkeypatch.setenv("TG_API_HASH", "hash-value")
    monkeypatch.setenv("TG_SESSION", "session-string")
    monkeypatch.setattr(tg_client_module, "StringSession", DummySession)
    monkeypatch.setattr(tg_client_module, "TelegramClient", DummyTelegramClient)

    client = tg_client_module.make_client()

    assert isinstance(client, DummyTelegramClient)
    assert captured["session"] == "session-string"
    assert captured["client_args"][1:] == (12345, "hash-value")
