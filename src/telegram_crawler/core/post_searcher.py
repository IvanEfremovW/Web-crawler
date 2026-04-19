import logging

from telethon import TelegramClient

from ..models.post import TGPost

log = logging.getLogger(__name__)

SPBGU_KEYWORDS = [
    "спбгу",
    "санкт-петербургский государственный университет",
    "петербургский государственный университет",
]

MGU_KEYWORDS = [
    "мгу",
    "мгу имени ломоносова",
    "мгу им ломоносова",
    "московский государственный университет",
    "московский госуниверситет",
]

UNIVERSITY_KEYWORDS: dict[str, list[str]] = {
    "spbgu": SPBGU_KEYWORDS,
    "mgu": MGU_KEYWORDS,
}


async def search_mentions(
    client: TelegramClient,
    channel_id: int,
    university: str,
    max_posts: int = 200,
    date_from_ts: int = 0,
    date_to_ts: int = 0,
) -> list[TGPost]:
    keywords = UNIVERSITY_KEYWORDS.get(university.lower(), [university.lower()])
    seen_ids: set[int] = set()
    posts: list[TGPost] = []

    try:
        entity = await client.get_entity(channel_id)
        username = getattr(entity, "username", "") or ""
    except Exception as e:
        log.warning("Cannot get entity %d: %s", channel_id, e)
        return []

    for keyword in keywords:
        offset_id = 0
        fetched = 0

        while fetched < max_posts:
            batch = min(100, max_posts - fetched)
            try:
                messages = await client.get_messages(
                    entity,
                    limit=batch,
                    search=keyword,
                    offset_id=offset_id,
                )
            except Exception as e:
                log.warning("Channel %d search error: %s", channel_id, e)
                break

            if not messages:
                break

            hit_cutoff = False
            for msg in messages:
                msg_ts = int(msg.date.timestamp()) if msg.date else 0
                if date_from_ts and msg_ts < date_from_ts:
                    hit_cutoff = True
                    break
                if date_to_ts and msg_ts > date_to_ts:
                    continue
                if msg.id in seen_ids:
                    continue
                seen_ids.add(msg.id)

                text = msg.text or msg.message or ""
                views = getattr(msg, "views", 0) or 0
                forwards = getattr(msg, "forwards", 0) or 0
                url = (
                    f"https://t.me/{username}/{msg.id}"
                    if username
                    else f"https://t.me/c/{channel_id}/{msg.id}"
                )

                posts.append(
                    TGPost(
                        id=msg.id,
                        channel_id=channel_id,
                        date=msg_ts,
                        text=text,
                        views=views,
                        forwards=forwards,
                        url=url,
                        matched_query=keyword,
                        channel_username=username,
                    )
                )

            fetched += len(messages)
            if hit_cutoff or len(messages) < batch:
                break
            offset_id = messages[-1].id

    log.info("Channel %d: %d matched posts", channel_id, len(posts))
    return posts
