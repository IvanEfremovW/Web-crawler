import os

from telethon import TelegramClient
from telethon.sessions import StringSession


def make_client() -> TelegramClient:
    api_id = int(os.environ["TG_API_ID"])
    api_hash = os.environ["TG_API_HASH"]
    session = os.getenv("TG_SESSION", "")
    return TelegramClient(StringSession(session), api_id, api_hash)
