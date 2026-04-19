# Отчет о тестировании

Проект: Web-crawler  
Дата: 2026-04-19  
Роль автора: Тестировщик-разработчик (QA + Dev)

## 1. Назначение документа

Документ фиксирует результаты функционального и технического тестирования текущей версии проекта, выполненного на локальном окружении, а также содержит оценку покрытия, ограничений и рисков.

## 2. Объект тестирования

Проверялись следующие части системы:
- API в [src/telegram_crawler/api/app.py](src/telegram_crawler/api/app.py)
- CLI в [src/telegram_crawler/cli.py](src/telegram_crawler/cli.py)
- Core-логика в [src/telegram_crawler/core/group_finder.py](src/telegram_crawler/core/group_finder.py) и [src/telegram_crawler/core/post_searcher.py](src/telegram_crawler/core/post_searcher.py)
- Модели и утилиты в [src/telegram_crawler/models/post.py](src/telegram_crawler/models/post.py), [src/telegram_crawler/models/result.py](src/telegram_crawler/models/result.py), [src/telegram_crawler/utils/exporter.py](src/telegram_crawler/utils/exporter.py), [src/telegram_crawler/core/tg_client.py](src/telegram_crawler/core/tg_client.py), [src/telegram_crawler/logger.py](src/telegram_crawler/logger.py)

## 3. Подход и методика

Применялись:
- Unit tests для локальной бизнес-логики
- Integration tests (HTTP) для проверки API-контуров
- Проверка line и branch покрытия

Особенности подхода:
- Внешние вызовы Telegram API заменялись моками/фейками
- Проверка ориентирована на стабильный автоматический прогон и регрессию

## 4. Тестовая среда

- ОС: Windows
- Python: venv проекта
- Инструменты: pytest, coverage, fastapi testclient

Команды запуска:
1. c:/spbu_projects/Web-crawler/.venv/Scripts/python.exe -m pytest -q
2. c:/spbu_projects/Web-crawler/.venv/Scripts/python.exe -m coverage run -m pytest -q
3. c:/spbu_projects/Web-crawler/.venv/Scripts/python.exe -m coverage run --branch -m pytest -q
4. c:/spbu_projects/Web-crawler/.venv/Scripts/python.exe -m coverage report -m

## 5. Состав тестового набора

| Группа | Файл | Тестов | Назначение |
|---|---|---:|---|
| API unit-level | [tests/test_api.py](tests/test_api.py) | 8 | Жизненный цикл job, отмена, обработка ошибок, экспортный alias, root/favicon |
| API integration HTTP | [tests/test_api_integration.py](tests/test_api_integration.py) | 4 | Проверка API через HTTP-контур FastAPI |
| CLI | [tests/test_cli.py](tests/test_cli.py) | 8 | Проверка env, auth/search/serve, маршрутизация main |
| Core channels | [tests/test_group_finder.py](tests/test_group_finder.py) | 2 | Фильтрация, сортировка, ограничение, кэш |
| Core posts | [tests/test_post_searcher.py](tests/test_post_searcher.py) | 3 | Фильтры дат, дедупликация, отказоустойчивость |
| Models | [tests/test_models.py](tests/test_models.py) | 2 | Корректность сериализации |
| Export | [tests/test_exporter.py](tests/test_exporter.py) | 1 | Экспорт JSON в файл |
| Client setup | [tests/test_tg_client.py](tests/test_tg_client.py) | 1 | Формирование клиента из env |
| Logging | [tests/test_logger.py](tests/test_logger.py) | 1 | Настройка логгирования |

Итого: 30 автоматических тестов.

## 6. Результаты выполнения

- Выполнено: 30 тестов
- Успешно: 30
- Неуспешно: 0
- Пропущено: 0

Статус: все реализованные тесты пройдены.

## 7. Покрытие кода

Сводно:
- Line coverage: 96% (828 statements, 34 missed)
- Branch coverage: 94% (104 branches, 16 partial)

Покрытие по ключевым модулям:

| Модуль | Line | Branch |
|---|---:|---:|
| [src/telegram_crawler/api/app.py](src/telegram_crawler/api/app.py) | 91% | 88% |
| [src/telegram_crawler/cli.py](src/telegram_crawler/cli.py) | 96% | 95% |
| [src/telegram_crawler/core/group_finder.py](src/telegram_crawler/core/group_finder.py) | 88% | 87% |
| [src/telegram_crawler/core/post_searcher.py](src/telegram_crawler/core/post_searcher.py) | 94% | 96% |
| [src/telegram_crawler/core/tg_client.py](src/telegram_crawler/core/tg_client.py) | 100% | 100% |
| [src/telegram_crawler/logger.py](src/telegram_crawler/logger.py) | 100% | 100% |
| [src/telegram_crawler/models/post.py](src/telegram_crawler/models/post.py) | 100% | 100% |
| [src/telegram_crawler/models/result.py](src/telegram_crawler/models/result.py) | 100% | 100% |
| [src/telegram_crawler/utils/exporter.py](src/telegram_crawler/utils/exporter.py) | 100% | 100% |

## 8. Что подтверждено тестами

Подтверждены следующие функциональные требования:
- API корректно создает и сопровождает задачу поиска
- API корректно отдает статусы, результаты и совместимый экспорт
- API корректно обрабатывает отсутствие обязательных переменных окружения
- API отвечает на служебные маршруты (root и favicon)
- Core-логика корректно обрабатывает фильтры, дедупликацию и кэширование
- CLI корректно валидирует env и запускает нужные команды

## 9. Дефекты и замечания

На текущем прогоне дефекты уровня test failure не обнаружены.

Замечания по качеству покрытия:
- Наиболее уязвимые по покрытию участки находятся в ветках исключений API и core-модулей
- Эти ветки частично искусственно воспроизводимы только через дополнительные негативные сценарии

## 10. Ограничения тестирования

- Реальный Telegram API в автотестах не используется
- E2E-тесты интерфейса не реализованы
- Нагрузочные и security-проверки не выполнялись

## 11. Оценка рисков

Средний остаточный риск:
- Возможны невыявленные проблемы в условиях реальной нагрузки
- Возможны edge-кейсы при нестандартных сетевых отказах внешних сервисов

Низкий остаточный риск:
- Базовая функциональность API/CLI/core и регрессия ключевых сценариев

## 12. Рекомендации

1. Добавить E2E сценарий frontend -> backend.
2. Добавить performance baseline и стресс-сценарий.
3. Добавить security-checklist и автоматические сканы зависимостей/образов.
4. Настроить quality gates в CI по line и branch coverage.

## 13. Заключение

Текущая версия проекта прошла автоматическое тестирование успешно: все реализованные тесты пройдены, базовая функциональность подтверждена, покрытие кода высокое. Отчет отражает фактическое состояние качества без завышения результатов.
