import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone

from telegram_crawler.core.post_searcher import UNIVERSITY_KEYWORDS, search_mentions


@dataclass
class FakeMessage:
    id: int
    date: datetime
    text: str = ""
    message: str = ""
    views: int = 0
    forwards: int = 0


@dataclass
class FakeEntity:
    id: int
    username: str = ""


class FakeClient:
    def __init__(self, messages_by_keyword: dict[str, list[list[FakeMessage]]]) -> None:
        self.messages_by_keyword = messages_by_keyword
        self.calls: list[tuple[int, str, int]] = []
        self.entity = FakeEntity(id=999, username="channel_name")

    async def get_entity(self, channel_id: int) -> FakeEntity:
        if channel_id == 404:
            raise RuntimeError("channel unavailable")
        return self.entity

    async def get_messages(
        self,
        entity: FakeEntity,
        limit: int,
        search: str,
        offset_id: int,
    ) -> list[FakeMessage]:
        self.calls.append((limit, search, offset_id))
        batches = self.messages_by_keyword.get(search, [])
        if offset_id == 0:
            index = 0
        elif offset_id == 1:
            index = 1
        else:
            index = 2
        return batches[index] if index < len(batches) else []


def test_search_mentions_filters_dedup_and_pagination() -> None:
    keyword_one, keyword_two, keyword_three = UNIVERSITY_KEYWORDS["spbgu"]
    first_batch = [
        FakeMessage(
            id=1,
            date=datetime(2026, 4, 10, tzinfo=timezone.utc),
            text="СПбГУ в первом сообщении",
            views=100,
            forwards=3,
        ),
        FakeMessage(
            id=2,
            date=datetime(2026, 4, 30, tzinfo=timezone.utc),
            text="слишком поздний пост",
        ),
    ]
    second_batch = [
        FakeMessage(
            id=1,
            date=datetime(2026, 4, 10, tzinfo=timezone.utc),
            text="дубль",
        ),
        FakeMessage(
            id=3,
            date=datetime(2026, 4, 11, tzinfo=timezone.utc),
            message="Пост про СПбГУ",
            views=7,
            forwards=1,
        ),
    ]
    client = FakeClient(
        {
            keyword_one: [first_batch, []],
            keyword_two: [second_batch, []],
        }
    )

    posts = asyncio.run(
        search_mentions(
            client,
            channel_id=123,
            university="spbgu",
            max_posts=2,
            date_from_ts=int(datetime(2026, 4, 1, tzinfo=timezone.utc).timestamp()),
            date_to_ts=int(datetime(2026, 4, 20, tzinfo=timezone.utc).timestamp()),
        )
    )

    assert [post.id for post in posts] == [1, 3]
    assert posts[0].matched_query == keyword_one
    assert posts[0].channel_username == "channel_name"
    assert posts[0].url == "https://t.me/channel_name/1"
    assert posts[1].matched_query == keyword_two
    assert client.calls == [
        (2, keyword_one, 0),
        (2, keyword_two, 0),
        (2, keyword_three, 0),
    ]


def test_search_mentions_stops_at_date_from_cutoff() -> None:
    keyword = UNIVERSITY_KEYWORDS["mgu"][0]
    client = FakeClient(
        {
            keyword: [
                [
                    FakeMessage(
                        id=10,
                        date=datetime(2026, 4, 15, tzinfo=timezone.utc),
                        text="свежий пост",
                    ),
                    FakeMessage(
                        id=11,
                        date=datetime(2026, 3, 1, tzinfo=timezone.utc),
                        text="старый пост",
                    ),
                ]
            ]
        }
    )

    posts = asyncio.run(
        search_mentions(
            client,
            channel_id=123,
            university="mgu",
            max_posts=10,
            date_from_ts=int(datetime(2026, 4, 1, tzinfo=timezone.utc).timestamp()),
        )
    )

    assert [post.id for post in posts] == [10]


def test_search_mentions_channel_unavailable() -> None:
    client = FakeClient({})

    posts = asyncio.run(search_mentions(client, channel_id=404, university="spbgu"))

    assert posts == []
