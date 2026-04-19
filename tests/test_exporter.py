from pathlib import Path

from telegram_crawler.models.post import TGPost
from telegram_crawler.models.result import CrawlResult
from telegram_crawler.utils.exporter import export_json


def test_export_json_writes_utf8(tmp_path) -> None:
    result = CrawlResult(
        university="spbgu",
        city="Санкт-Петербург",
        channels_searched=[1, 2],
        posts=[
            TGPost(
                id=1,
                channel_id=2,
                date=1_700_000_000,
                text="СПбГУ",
                views=10,
                forwards=1,
                url="https://t.me/test/1",
                matched_query="спбгу",
                channel_username="test",
            )
        ],
    )

    path = tmp_path / "nested" / "result.json"
    saved = export_json(result, str(path))

    assert Path(saved) == path.resolve()
    assert path.exists()
    content = path.read_text(encoding="utf-8")
    assert '"city": "Санкт-Петербург"' in content
    assert '"total_posts": 1' in content
