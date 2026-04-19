# Telegram University Mentions Crawler

Поисковый робот — автоматический сбор упоминаний **СПбГУ** и **МГУ** в постах городских Telegram-каналов.

## Требования

- [Docker](https://docs.docker.com/get-docker/) + Docker Compose
- [uv](https://docs.astral.sh/uv/getting-started/installation/) — только для шага авторизации
- Личный аккаунт Telegram

## Быстрый старт

### 1. Получить Telegram API credentials

1. Открыть [my.telegram.org](https://my.telegram.org) и войти под своим аккаунтом
2. Перейти в **API development tools** → создать приложение
3. Скопировать `api_id` (число) и `api_hash` (строка)

### 2. Авторизоваться (один раз, локально)

```bash
git clone https://github.com/liwander/Web-crawler.git
cd Web-crawler

cp .env.example .env
# Вписать TG_API_ID и TG_API_HASH в .env

uv sync
uv run tg-crawler auth
```

Скрипт спросит номер телефона и код подтверждения из Telegram.
После успешного входа выведет строку вида `1BVtsOK8Bu...` — вставить её в `.env`:

```
TG_SESSION=<строка из вывода>
```

> Авторизация привязана к вашему аккаунту. Каждый пользователь проходит её один раз со своими credentials. Шаг выполняется только локально — внутри Docker авторизоваться нельзя.

### 3. Запустить

```bash
docker compose up --build
```

- Веб-интерфейс: [http://localhost:3000](http://localhost:3000)
- Документация API: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## CLI (без Docker)

```bash
uv sync

# Упоминания СПбГУ
uv run tg-crawler search --university spbgu --output spbgu.json

# Упоминания МГУ
uv run tg-crawler search --university mgu --output mgu.json

# Оба университета
uv run tg-crawler search --all --output results.json

# Запустить только API-сервер
uv run tg-crawler serve --port 8000
```

## API

```
POST   /search              { university, city, count, channel_count, min_members, date_from, date_to }
GET    /jobs/{id}           { status, progress, percent, error }
GET    /jobs/{id}/results   результаты в JSON
DELETE /jobs/{id}           отменить задачу
```
