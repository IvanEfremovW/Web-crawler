"""
QA: models

- TGPost: все поля сериализуются в dict корректно (дата, url, views)
- CrawlResult.to_dict(): список posts сохраняет matched_query и channel_username
- CrawlResult.to_dict(): timestamp конвертируется в ISO-строку
"""

import pytest


@pytest.mark.skip(reason="заглушка для QA")
def test_tgpost_to_dict() -> None:
    pass


@pytest.mark.skip(reason="заглушка для QA")
def test_crawl_result_to_dict() -> None:
    pass
