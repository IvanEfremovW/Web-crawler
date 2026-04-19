"""
QA: group_finder

- find_city_channels: возвращает не более count каналов
- find_city_channels: каналы отсортированы по participants_count по убыванию
- find_city_channels: каналы с менее min_members подписчиков не попадают в результат
- cache: повторный вызов с теми же параметрами в течение 4 часов не обращается к Telegram
- cache: истёкший кэш (> 4 ч) запускает новый поиск
- seed channels: каналы из SEED_CHANNELS добавляются даже если contacts.Search их не нашёл
"""

import pytest


@pytest.mark.skip(reason="требует реального Telegram-клиента — заглушка для QA")
def test_channel_count_cap() -> None:
    pass


@pytest.mark.skip(reason="требует реального Telegram-клиента — заглушка для QA")
def test_min_members_filter() -> None:
    pass


@pytest.mark.skip(reason="заглушка для QA")
def test_cache_hit() -> None:
    pass
