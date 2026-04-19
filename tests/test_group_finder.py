import asyncio
from dataclasses import dataclass

import telegram_crawler.core.group_finder as group_finder


@dataclass
class FakeChannel:
    id: int
    title: str
    participants_count: int = 0
    username: str = ""


@dataclass
class FakeSearchResult:
    chats: list[FakeChannel]


@dataclass
class FakeRecommendationResult:
    chats: list[FakeChannel]


class FakeClient:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.messages: dict[int, list[object]] = {}
        self.entities: dict[str, FakeChannel] = {}

    async def __call__(self, request: object) -> object:
        self.calls.append(request.__class__.__name__)
        if request.__class__.__name__ == "SearchRequest":
            return FakeSearchResult(
                chats=[
                    FakeChannel(id=1, title="Search A", participants_count=50_000),
                    FakeChannel(id=2, title="Low member", participants_count=1_000),
                ]
            )
        return FakeRecommendationResult(
            chats=[
                FakeChannel(id=3, title="Recommended", participants_count=40_000),
                FakeChannel(id=2, title="Duplicate low", participants_count=1_000),
            ]
        )

    async def get_entity(self, username: str) -> FakeChannel:
        if username not in self.entities:
            raise RuntimeError(f"missing {username}")
        return self.entities[username]

    async def get_messages(self, channel: FakeChannel, limit: int) -> list[object]:
        return self.messages.get(channel.id, [])


def test_find_city_channels_filters_sorts_and_limits(monkeypatch) -> None:
    group_finder._channel_cache.clear()
    monkeypatch.setattr(group_finder, "Channel", FakeChannel)
    monkeypatch.setattr(group_finder.time, "time", lambda: 1_000.0)

    client = FakeClient()
    client.entities.update(
        {
            "@fontanka_spb": FakeChannel(id=4, title="Seed", participants_count=45_000),
            "@mention_one": FakeChannel(
                id=5, title="Mention", participants_count=48_000
            ),
        }
    )

    class FakeMessage:
        def __init__(self, text: str) -> None:
            self.text = text
            self.message = text

    client.messages = {
        1: [FakeMessage("Смотрите @mention_one")],
        4: [FakeMessage("Без упоминаний")],
    }

    channels = asyncio.run(
        group_finder.find_city_channels(
            client, "Санкт-Петербург", count=3, min_members=10_000
        )
    )

    assert channels == [1, 5, 4]
    assert client.calls.count("SearchRequest") == 1
    assert client.calls.count("GetChannelRecommendationsRequest") >= 1


def test_find_city_channels_cache_hit(monkeypatch) -> None:
    group_finder._channel_cache.clear()
    monkeypatch.setattr(group_finder, "Channel", FakeChannel)
    monkeypatch.setattr(group_finder.time, "time", lambda: 2_000.0)

    client = FakeClient()
    client.entities["@fontanka_spb"] = FakeChannel(
        id=4, title="Seed", participants_count=45_000
    )

    first = asyncio.run(
        group_finder.find_city_channels(
            client, "Санкт-Петербург", count=2, min_members=10_000
        )
    )
    second = asyncio.run(
        group_finder.find_city_channels(
            client, "Санкт-Петербург", count=2, min_members=10_000
        )
    )

    assert first == second
    assert client.calls.count("SearchRequest") == 1
