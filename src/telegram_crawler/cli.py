import argparse
import asyncio
import json
import os
import sys
from datetime import datetime

from dotenv import load_dotenv

from .core.group_finder import find_city_channels
from .core.post_searcher import search_mentions
from .core.tg_client import make_client
from .models.result import CrawlResult
from .utils.exporter import export_json


def _check_env() -> None:
    load_dotenv()
    missing = [
        v for v in ("TG_API_ID", "TG_API_HASH", "TG_SESSION") if not os.getenv(v)
    ]
    if missing:
        print(f"Ошибка: не заданы переменные: {', '.join(missing)}", file=sys.stderr)
        print("Запустите: tg-crawler auth", file=sys.stderr)
        sys.exit(1)


async def _do_auth() -> None:
    load_dotenv()
    api_id = os.getenv("TG_API_ID")
    api_hash = os.getenv("TG_API_HASH")
    if not api_id or not api_hash:
        print("Ошибка: TG_API_ID и TG_API_HASH должны быть в .env", file=sys.stderr)
        sys.exit(1)

    from telethon.sessions import StringSession
    from telethon import TelegramClient

    client = TelegramClient(StringSession(), int(api_id), api_hash)
    await client.start()  # интерактивно спросит телефон + код
    session_string = client.session.save()
    await client.disconnect()

    print("\nАвторизация успешна!")
    print(f"\nДобавь в .env:\nTG_SESSION={session_string}")


async def _do_search(args: argparse.Namespace) -> None:
    _check_env()
    universities = ["spbgu", "mgu"] if args.all else [args.university]
    city_map = {"spbgu": "Санкт-Петербург", "mgu": "Москва"}

    client = make_client()
    await client.connect()

    for uni in universities:
        city = args.city if args.city else city_map.get(uni, "Москва")
        print(f"[{uni.upper()}] Ищем каналы для '{city}'...")

        channel_ids = await find_city_channels(client, city, count=args.channels)
        print(f"[{uni.upper()}] Найдено {len(channel_ids)} каналов. Ищем упоминания...")

        posts = []
        for i, cid in enumerate(channel_ids, 1):
            found = await search_mentions(client, cid, uni, max_posts=args.count)
            posts.extend(found)
            print(
                f"  Канал {cid} ({i}/{len(channel_ids)}): найдено {len(found)} постов"
            )

        result = CrawlResult(
            university=uni,
            city=city,
            channels_searched=channel_ids,
            posts=posts,
            timestamp=datetime.now(),
        )

        if args.output:
            out = (
                args.output
                if len(universities) == 1
                else args.output.replace(".json", f"_{uni}.json")
            )
            saved = export_json(result, out)
            print(f"[{uni.upper()}] Сохранено {result.total_posts} постов → {saved}")
        else:
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))

    await client.disconnect()


def cmd_auth(args: argparse.Namespace) -> None:
    asyncio.run(_do_auth())


def cmd_search(args: argparse.Namespace) -> None:
    asyncio.run(_do_search(args))


def cmd_serve(args: argparse.Namespace) -> None:
    try:
        import uvicorn
    except ImportError:
        print("Ошибка: установите uvicorn (uv sync)", file=sys.stderr)
        sys.exit(1)
    uvicorn.run(
        "telegram_crawler.api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="tg-crawler",
        description="Telegram-парсер упоминаний СПбГУ и МГУ в городских каналах",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # auth
    auth_parser = subparsers.add_parser(
        "auth", help="Авторизация в Telegram (первый запуск)"
    )
    auth_parser.set_defaults(func=cmd_auth)

    # search
    search_parser = subparsers.add_parser("search", help="Поиск упоминаний")
    uni_group = search_parser.add_mutually_exclusive_group(required=True)
    uni_group.add_argument("--university", choices=["spbgu", "mgu"])
    uni_group.add_argument("--all", action="store_true", help="Оба университета")
    search_parser.add_argument(
        "--city", help="Город (по умолчанию: автоматически по вузу)"
    )
    search_parser.add_argument(
        "--count", type=int, default=200, help="Макс. постов на канал"
    )
    search_parser.add_argument(
        "--channels", type=int, default=20, help="Кол-во каналов для поиска"
    )
    search_parser.add_argument("--output", "-o", help="Путь к JSON файлу результатов")
    search_parser.set_defaults(func=cmd_search)

    # serve
    serve_parser = subparsers.add_parser("serve", help="Запустить REST API сервер")
    serve_parser.add_argument("--host", default="0.0.0.0")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--reload", action="store_true")
    serve_parser.set_defaults(func=cmd_serve)

    args = parser.parse_args()
    args.func(args)
