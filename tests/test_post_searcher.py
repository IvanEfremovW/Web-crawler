"""
QA: post_searcher

- keywords: UNIVERSITY_KEYWORDS содержит все ожидаемые ключевые слова для spbgu и mgu
- date filter: посты старше date_from_ts не попадают в результат
- date filter: посты новее date_to_ts пропускаются, но fetch продолжается
- dedup: один и тот же msg.id не добавляется дважды при пересечении keyword-запросов
- pagination: fetched < max_posts — цикл останавливается при исчерпании сообщений
- error handling: недоступный канал возвращает [] без исключений
"""

import pytest


@pytest.mark.skip(reason="требует реального Telegram-клиента — заглушка для QA")
def test_search_mentions_date_filter() -> None:
    pass


@pytest.mark.skip(reason="требует реального Telegram-клиента — заглушка для QA")
def test_search_mentions_deduplication() -> None:
    pass


@pytest.mark.skip(reason="требует реального Telegram-клиента — заглушка для QA")
def test_search_mentions_channel_unavailable() -> None:
    pass
