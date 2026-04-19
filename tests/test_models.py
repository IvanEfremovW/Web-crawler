from datetime import datetime, timezone

from telegram_crawler.models.post import TGPost
from telegram_crawler.models.result import CrawlResult


def test_tgpost_to_dict() -> None:
    post = TGPost(
        id=42,
        channel_id=100500,
        date=1_700_000_000,
        text="СПбГУ в новостях",
        views=123,
        forwards=7,
        url="https://t.me/test/42",
        matched_query="спбгу",
        channel_username="test",
    )

    assert post.to_dict() == {
        "id": 42,
        "channel_id": 100500,
        "channel_username": "test",
        "date": 1_700_000_000,
        "text": "СПбГУ в новостях",
        "views": 123,
        "forwards": 7,
        "url": "https://t.me/test/42",
        "matched_query": "спбгу",
    }


def test_crawl_result_to_dict() -> None:
    post = TGPost(
        id=1,
        channel_id=2,
        date=1_700_000_001,
        text="МГУ",
        views=10,
        forwards=0,
        url="https://t.me/test/1",
        matched_query="мгу",
        channel_username="channel",
    )
    timestamp = datetime(2026, 4, 19, 12, 30, tzinfo=timezone.utc)
    result = CrawlResult(
        university="mgu",
        city="Москва",
        channels_searched=[11, 22],
        posts=[post],
        timestamp=timestamp,
    )

    data = result.to_dict()

    assert result.total_posts == 1
    assert data == {
        "university": "mgu",
        "city": "Москва",
        "channels_searched": [11, 22],
        "total_posts": 1,
        "timestamp": timestamp.isoformat(),
        "posts": [post.to_dict()],
    }
