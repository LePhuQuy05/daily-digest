"""Keyword search across saved edition sidecars in ``output/editions/``."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date as date_type
from pathlib import Path

from daily_digest.edition import SNAPSHOT_DIR, load_edition

_DATE_FILE_RE = re.compile(r"^digest-(\d{4}-\d{2}-\d{2})\.json$")
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)

_FIELD_WEIGHTS = (
    ("title", 10),
    ("why", 4),
    ("llm_summary", 3),
    ("summary", 2),
    ("source", 1),
)


@dataclass(frozen=True)
class SearchHit:
    date: str
    uid: str
    title: str
    section: str
    source: str
    url: str
    why: str
    summary: str
    score: int


def _tokens(query: str) -> list[str]:
    return _TOKEN_RE.findall(query.lower())


def _score(texts: dict[str, str], tokens: list[str], phrase: str) -> int:
    score = 0
    for field, weight in _FIELD_WEIGHTS:
        text = texts.get(field, "")
        if not text:
            continue
        for token in tokens:
            score += weight * len(re.findall(rf"\b{re.escape(token)}\b", text))
        if len(tokens) > 1 and phrase in text:
            score += 25 if field == "title" else 5
    return score


def edition_dates(output_dir: Path) -> list[str]:
    """All snapshot dates present under ``output_dir/editions/``, newest first."""
    directory = Path(output_dir) / SNAPSHOT_DIR
    if not directory.is_dir():
        return []
    dates = [
        match.group(1)
        for path in directory.iterdir()
        if (match := _DATE_FILE_RE.match(path.name))
    ]
    return sorted(dates, reverse=True)


def search_archive(
    output_dir: Path,
    query: str,
    *,
    limit: int = 20,
    section: str | None = None,
    since: str | None = None,
) -> list[SearchHit]:
    """Rank archived items by weighted keyword matches; newest wins ties."""
    tokens = _tokens(query)
    if not tokens or limit <= 0:
        return []
    phrase = " ".join(tokens)
    scored: list[tuple[int, int, int, SearchHit]] = []
    for date in edition_dates(output_dir):
        if since and date < since:
            continue
        edition = load_edition(Path(output_dir), date)
        if edition is None:
            continue
        try:
            ordinal = date_type.fromisoformat(date).toordinal()
        except ValueError:
            continue
        for index, item in enumerate(edition.ranked):
            if section and item.section != section:
                continue
            texts = {
                "title": item.item.title.lower(),
                "why": item.why.lower(),
                "llm_summary": (item.llm_summary or "").lower(),
                "summary": item.item.summary.lower(),
                "source": (item.item.source or "").lower(),
            }
            score = _score(texts, tokens, phrase)
            if score <= 0:
                continue
            hit = SearchHit(
                date=date,
                uid=item.item.id,
                title=item.item.title,
                section=str(item.section),
                source=item.item.source,
                url=item.item.url,
                why=item.why,
                summary=item.llm_summary or item.item.summary,
                score=score,
            )
            scored.append((-score, -ordinal, index, hit))
    scored.sort(key=lambda row: row[:3])
    return [hit for _, _, _, hit in scored[:limit]]
