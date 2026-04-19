import asyncio
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..core.group_finder import find_city_channels
from ..core.post_searcher import search_mentions
from ..core.tg_client import make_client
from ..logger import setup_logging
from ..models.result import CrawlResult

load_dotenv()
setup_logging()
log = logging.getLogger(__name__)

app = FastAPI(title="Telegram University Mentions Crawler", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_jobs: dict[str, dict] = {}


class SearchRequest(BaseModel):
    university: Literal["spbgu", "mgu", "all"]
    city: str = "auto"
    count: int = 200
    min_members: int = 10_000
    channel_count: int = 20
    date_from: str | None = None  # YYYY-MM-DD
    date_to: str | None = None  # YYYY-MM-DD


class JobStatus(BaseModel):
    job_id: str
    status: Literal["pending", "running", "done", "error"]
    progress: str = ""
    percent: int = 0
    error: str | None = None


@app.get("/")
async def root() -> dict:
    return {
        "service": "telegram-crawler-api",
        "status": "ok",
        "docs": "/docs",
    }


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
    return Response(status_code=204)


@app.post("/search", response_model=JobStatus)
async def start_search(req: SearchRequest) -> JobStatus:
    for var in ("TG_API_ID", "TG_API_HASH", "TG_SESSION"):
        if not os.getenv(var):
            raise HTTPException(status_code=500, detail=f"{var} not set in .env")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "status": "pending",
        "progress": "Создана задача",
        "percent": 0,
        "result": None,
        "error": None,
        "cancelled": False,
    }
    asyncio.create_task(_run_search(job_id, req))
    return JobStatus(
        job_id=job_id, status="pending", progress="Создана задача", percent=0
    )


@app.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str) -> JobStatus:
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatus(
        job_id=job_id,
        status=job["status"],
        progress=job["progress"],
        percent=job.get("percent", 0),
        error=job["error"],
    )


@app.delete("/jobs/{job_id}")
async def cancel_job(job_id: str) -> dict:
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] in ("pending", "running"):
        job["cancelled"] = True
        job["status"] = "error"
        job["error"] = "Отменено пользователем"
        job["progress"] = "Отменено"
    return {"ok": True}


@app.get("/jobs/{job_id}/results")
async def get_job_results(job_id: str) -> dict:
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "done":
        raise HTTPException(status_code=409, detail=f"Job is {job['status']}")
    return job["result"]


@app.get("/jobs/{job_id}/export/report")
async def export_job_report(job_id: str) -> dict:
    # Backward-compatible export route used by older frontend versions.
    return await get_job_results(job_id)


async def _run_search(job_id: str, req: SearchRequest) -> None:
    job = _jobs[job_id]
    log.info("Job %s started: university=%s city=%s", job_id, req.university, req.city)
    try:
        job["status"] = "running"

        date_from_ts = 0
        date_to_ts = 0
        try:
            if req.date_from:
                date_from_ts = int(
                    datetime.strptime(req.date_from, "%Y-%m-%d")
                    .replace(tzinfo=timezone.utc)
                    .timestamp()
                )
            if req.date_to:
                date_to_ts = int(
                    datetime.strptime(req.date_to, "%Y-%m-%d")
                    .replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
                    .timestamp()
                )
        except ValueError:
            pass

        universities = ["spbgu", "mgu"] if req.university == "all" else [req.university]
        city_map = {"spbgu": "Санкт-Петербург", "mgu": "Москва"}
        all_results: list[dict] = []

        client = make_client()
        await client.connect()

        # Phase 1 (0–15%): find channels for all universities
        uni_jobs: list[tuple[str, str, list[int]]] = []
        for i, uni in enumerate(universities):
            city = req.city if req.city != "auto" else city_map[uni]
            job["progress"] = f"Ищем каналы для {city}…"
            job["percent"] = int(5 + 10 * i / len(universities))
            channel_ids = await find_city_channels(
                client, city, count=req.channel_count, min_members=req.min_members
            )
            uni_jobs.append((uni, city, channel_ids))
            log.info("Channels found for %s: %d", uni, len(channel_ids))

        total_channels = sum(len(cids) for _, _, cids in uni_jobs)
        processed = 0
        sem = asyncio.Semaphore(10)

        # Phase 2 (15–95%): parallel post search (up to 5 channels at once)
        for uni, city, channel_ids in uni_jobs:
            if job.get("cancelled"):
                break

            async def search_one(cid: int, idx: int) -> list:
                if job.get("cancelled"):
                    return []
                async with sem:
                    if job.get("cancelled"):
                        return []
                    job["progress"] = (
                        f"[{uni.upper()}] канал {idx + 1}/{total_channels}"
                    )
                    job["percent"] = 15 + int(80 * idx / max(total_channels, 1))
                    return await search_mentions(
                        client, cid, uni, req.count, date_from_ts, date_to_ts
                    )

            results_per_channel = await asyncio.gather(
                *[search_one(cid, processed + i) for i, cid in enumerate(channel_ids)]
            )
            processed += len(channel_ids)

            posts = [p for batch in results_per_channel for p in batch]
            result = CrawlResult(
                university=uni,
                city=city,
                channels_searched=channel_ids,
                posts=posts,
                timestamp=datetime.now(),
            )
            all_results.append(result.to_dict())

        await client.disconnect()
        if job.get("cancelled"):
            return
        job["status"] = "done"
        job["progress"] = "Готово"
        job["percent"] = 100
        job["result"] = {"results": all_results}

    except Exception as e:
        log.exception("Job %s failed: %s", job_id, e)
        job["status"] = "error"
        job["error"] = str(e)
        job["progress"] = "Ошибка"
