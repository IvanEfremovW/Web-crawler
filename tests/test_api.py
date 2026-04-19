"""
QA: FastAPI endpoints

- POST /search: без переменных окружения TG_API_ID/TG_API_HASH/TG_SESSION → 500
- POST /search: валидный запрос возвращает job_id и status=pending
- GET /jobs/{id}: несуществующий id → 404
- GET /jobs/{id}: статус меняется pending → running → done по мере выполнения
- GET /jobs/{id}/results: до завершения → 409; после → 200 с полем results
- DELETE /jobs/{id}: несуществующий id → 404
- DELETE /jobs/{id}: работающая задача получает статус error и progress=Отменено
"""

import pytest


@pytest.mark.skip(reason="заглушка для QA")
def test_search_missing_env() -> None:
    pass


@pytest.mark.skip(reason="заглушка для QA")
def test_job_lifecycle() -> None:
    pass


@pytest.mark.skip(reason="заглушка для QA")
def test_cancel_running_job() -> None:
    pass
