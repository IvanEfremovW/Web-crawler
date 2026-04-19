import json
from pathlib import Path

from ..models.result import CrawlResult


def export_json(result: CrawlResult, path: str) -> str:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
    return str(out.resolve())
