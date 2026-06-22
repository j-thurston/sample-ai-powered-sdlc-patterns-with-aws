"""AWS Blocks catalog — load, search, filter from bundled JSON."""

import json
from pathlib import Path
from typing import Optional

_CATALOG: Optional[dict] = None
_CATALOG_PATH = Path(__file__).parent.parent / "data" / "blocks-catalog.json"


def _load() -> dict:
    global _CATALOG
    if _CATALOG is None:
        if _CATALOG_PATH.exists():
            _CATALOG = json.loads(_CATALOG_PATH.read_text())
        else:
            _CATALOG = {"version": "1.0", "blocks": []}
    return _CATALOG


def get_all_blocks() -> list[dict]:
    return _load()["blocks"]


def get_block(name: str) -> Optional[dict]:
    for b in get_all_blocks():
        if b["name"].lower() == name.lower():
            return b
    return None


def search_blocks(query: str) -> list[dict]:
    q = query.lower()
    results = []
    for b in get_all_blocks():
        score = 0
        if q in b["name"].lower():
            score += 5
        if q in b.get("description", "").lower():
            score += 3
        for kw in b.get("keywords", []):
            if q in kw.lower():
                score += 2
        if score > 0:
            results.append((score, b))
    results.sort(key=lambda x: -x[0])
    return [b for _, b in results]


def filter_by_category(category: str) -> list[dict]:
    return [b for b in get_all_blocks() if b.get("category") == category]
