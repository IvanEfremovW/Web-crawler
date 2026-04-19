import logging
import re
import time

from telethon import TelegramClient
from telethon.tl.functions.channels import GetChannelRecommendationsRequest
from telethon.tl.functions.contacts import SearchRequest
from telethon.tl.types import Channel

MENTION_RE = re.compile(r"@([a-zA-Z0-9_]{5,32})")
MENTION_SCAN_POSTS = 50

log = logging.getLogger(__name__)

_channel_cache: dict[str, tuple[float, list[int]]] = {}
CACHE_TTL_SEC = 4 * 3600

# Known city channels that contacts.Search may miss (checked by city name, lowercase)
SEED_CHANNELS: dict[str, list[str]] = {
    "санкт-петербург": [
        "@fontanka_spb",
        "@bumaga_media",
        "@spb_today",
        "@peterburg_news",
        "@petersburgonline",
    ],
    "москва": [
        "@moskvichmag",
        "@mskagency",
        "@the_moscow_post",
        "@mosday",
        "@moscowach",
    ],
}


async def _find_mentioned_channels(
    client: TelegramClient,
    channels: list[Channel],
    seen_ids: set[int],
) -> list[Channel]:
    found: list[Channel] = []
    for ch in channels:
        try:
            msgs = await client.get_messages(ch, limit=MENTION_SCAN_POSTS)
        except Exception as e:
            log.warning("Cannot scan posts of '%s': %s", getattr(ch, "title", ch), e)
            continue
        usernames: set[str] = set()
        for msg in msgs:
            text = getattr(msg, "text", "") or getattr(msg, "message", "") or ""
            usernames.update(MENTION_RE.findall(text))
        for username in usernames:
            try:
                entity = await client.get_entity("@" + username)
                if isinstance(entity, Channel) and entity.id not in seen_ids:
                    seen_ids.add(entity.id)
                    found.append(entity)
                    log.info("Mention-discovered channel: @%s", username)
            except Exception:
                pass
    return found


async def _get_recommendations(
    client: TelegramClient, entity: Channel
) -> list[Channel]:
    try:
        result = await client(GetChannelRecommendationsRequest(channel=entity))
        return [c for c in result.chats if isinstance(c, Channel)]
    except Exception as e:
        log.warning(
            "GetChannelRecommendations failed for %s: %s",
            getattr(entity, "title", entity),
            e,
        )
        return []


async def find_city_channels(
    client: TelegramClient,
    city: str,
    count: int = 20,
    min_members: int = 10_000,
) -> list[int]:
    cache_key = f"{city.lower()}_{count}_{min_members}"
    if cache_key in _channel_cache:
        ts, ids = _channel_cache[cache_key]
        if time.time() - ts < CACHE_TTL_SEC:
            log.info("Cache hit for '%s': %d channels", city, len(ids))
            return ids

    seen_ids: set[int] = set()
    candidates: list[Channel] = []

    # Step 1: contacts.Search
    try:
        result = await client(SearchRequest(q=city, limit=count))
        for chat in result.chats:
            if isinstance(chat, Channel) and chat.id not in seen_ids:
                seen_ids.add(chat.id)
                candidates.append(chat)
        log.info("contacts.Search('%s'): %d channels", city, len(candidates))
    except Exception as e:
        log.error("contacts.Search failed: %s", e)

    # Step 2: seed channels for this city
    seed_usernames = SEED_CHANNELS.get(city.lower(), [])
    for username in seed_usernames:
        try:
            entity = await client.get_entity(username)
            if isinstance(entity, Channel) and entity.id not in seen_ids:
                seen_ids.add(entity.id)
                candidates.append(entity)
                log.info("Seed channel added: %s", username)
        except Exception as e:
            log.warning("Seed channel %s not found: %s", username, e)

    # Step 3: level-1 recommendations from search results + seeds
    base = list(candidates)
    level1_new: list[Channel] = []
    for ch in base:
        for rec in await _get_recommendations(client, ch):
            if rec.id not in seen_ids:
                seen_ids.add(rec.id)
                candidates.append(rec)
                level1_new.append(rec)
    log.info("After level-1 recommendations: %d candidates", len(candidates))

    # Step 4: level-2 recommendations from channels found at level 1
    for ch in level1_new:
        for rec in await _get_recommendations(client, ch):
            if rec.id not in seen_ids:
                seen_ids.add(rec.id)
                candidates.append(rec)
    log.info("After level-2 recommendations: %d candidates", len(candidates))

    # Step 5: discover channels via @mentions in posts of base channels
    mentioned = await _find_mentioned_channels(client, base, seen_ids)
    candidates.extend(mentioned)
    log.info("After mention scanning: %d candidates", len(candidates))

    # Step 6: filter by min_members, sort by audience size desc, cap to count
    filtered = [
        ch
        for ch in candidates
        if (getattr(ch, "participants_count", 0) or 0) >= min_members
    ]
    filtered.sort(
        key=lambda ch: getattr(ch, "participants_count", 0) or 0, reverse=True
    )
    filtered = filtered[:count]

    channel_ids = []
    for ch in filtered:
        members = getattr(ch, "participants_count", 0) or 0
        log.info(
            "Channel: [%d] %s (%d members)", ch.id, getattr(ch, "title", "?"), members
        )
        channel_ids.append(ch.id)

    log.info(
        "Found %d channels for '%s' (from %d candidates)",
        len(channel_ids),
        city,
        len(candidates),
    )
    _channel_cache[cache_key] = (time.time(), channel_ids)
    return channel_ids
