"""Weekly review aggregated from archived edition sidecars (no new fetch)."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from daily_digest.archive import edition_dates
from daily_digest.edition import load_edition
from daily_digest.feedback import aggregate, read_feedback
from daily_digest.model import RankedItem

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_STOPWORDS = frozenset(
    ["the", "and", "for", "with", "from", "this", "that", "into", "over", "under", "more", "than", "then", "them", "they", "what", "when", "where", "which", "while", "with", "without", "within", "about", "after", "before", "between", "through", "during", "each", "other", "some", "such", "only", "also", "just", "like", "made", "makes", "make", "using", "used", "use", "uses", "new", "first", "paper", "papers", "model", "models", "llm", "ai", "work", "show", "results", "than", "then", "them", "these", "those", "their", "there", "have", "has", "had", "are", "was", "were", "summary", "abstract", "arxiv", "will", "would", "can", "could", "should", "may", "might", "must", "not", "but", "its", "it", "as", "at", "on", "in", "of", "to", "a", "an", "by", "or", "is", "be", "các", "của", "cho", "không", "được", "này", "một", "những", "đã", "đang", "là", "có", "thể", "khi", "vào", "trong", "trên", "với", "để", "từ", "hơn", "như", "cũng", "sẽ", "bị", "cho", "đến", "qua", "lại", "vẫn", "còn", "làm", "được", "đáng", "dùng", "bằng", "theo", "thêm", "thay", "chạy", "thực", "hiện", "việc", "người", "tham", "định", "tiếp", "điểm", "hiệu", "hướng", "dụng"]
)
_MIN_TOKEN_LEN = 4
MAX_HIGHLIGHTS = 30


@dataclass(frozen=True)
class TopicTrend:
    token: str
    days: int
    mentions: int
    example_uids: tuple[str, ...] = ()
    last_date: str = ""


@dataclass(frozen=True)
class WeeklyReport:
    start: str
    end: str
    edition_dates: tuple[str, ...] = ()
    total_items: int = 0
    unique_items: int = 0
    trends: tuple[TopicTrend, ...] = ()
    liked_uids: tuple[str, ...] = ()
    saved_uids: tuple[str, ...] = ()
    highlights: tuple[RankedItem, ...] = field(default_factory=tuple)


def _tokens(item: RankedItem) -> set[str]:
    text = " ".join(
        [
            item.item.title,
            item.why,
            item.llm_summary or item.item.summary,
        ]
    ).lower()
    text = unicodedata.normalize("NFC", text)
    return {
        token
        for token in _TOKEN_RE.findall(text)
        if len(token) >= _MIN_TOKEN_LEN and token not in _STOPWORDS
    }


def build_weekly_report(
    output_dir: Path,
    feedback_path: Path,
    *,
    end_date: str | None = None,
    days: int = 7,
    window_days: int = 14,
) -> WeeklyReport:
    """Aggregate the last ``days`` editions ending at ``end_date`` (or newest)."""
    output_dir = Path(output_dir)
    available = edition_dates(output_dir)
    if not available:
        end = end_date or ""
        return WeeklyReport(start=end, end=end, edition_dates=())
    end = end_date or available[0]
    try:
        end_d = date.fromisoformat(end)
    except ValueError:
        end_d = date.fromisoformat(available[0])
        end = available[0]
    start_d = end_d - timedelta(days=max(1, days) - 1)
    start = start_d.isoformat()
    selected = [d for d in available if start <= d <= end]
    selected.sort()

    by_uid: dict[str, RankedItem] = {}
    token_days: dict[str, set[str]] = defaultdict(set)
    token_mentions: Counter[str] = Counter()
    token_examples: dict[str, list[str]] = defaultdict(list)
    token_last: dict[str, str] = {}
    total = 0

    for day in selected:
        edition = load_edition(output_dir, day)
        if edition is None:
            continue
        for item in edition.ranked:
            total += 1
            by_uid[item.item.id] = item  # newest occurrence wins
            for token in _tokens(item):
                token_days[token].add(day)
                token_mentions[token] += 1
                if item.item.id not in token_examples[token]:
                    token_examples[token].append(item.item.id)
                token_last[token] = day

    trends = tuple(
        TopicTrend(
            token=token,
            days=len(token_days[token]),
            mentions=token_mentions[token],
            example_uids=tuple(token_examples[token][:3]),
            last_date=token_last[token],
        )
        for token in sorted(
            token_days,
            key=lambda t: (-len(token_days[t]), -token_mentions[t], t),
        )
        if len(token_days[token]) >= 2
    )[:10]

    agg = aggregate(read_feedback(Path(feedback_path)), end, window_days)
    liked = tuple(entry["uid"] for entry in agg.likes if entry.get("uid") in by_uid)
    saved = tuple(uid for uid in agg.saved if uid in by_uid)

    highlights: list[RankedItem] = []
    seen: set[str] = set()

    def add(uid: str) -> None:
        if uid in by_uid and uid not in seen:
            seen.add(uid)
            highlights.append(by_uid[uid])

    for uid in liked:
        add(uid)
    for uid in saved:
        add(uid)
    cited = sorted(
        by_uid.values(),
        key=lambda it: (-(it.item.citations or 0), it.item.id),
    )
    for item in cited:
        if (item.item.citations or 0) > 0:
            add(item.item.id)
    for trend in trends:
        for uid in trend.example_uids:
            add(uid)
    # Fill remaining slots newest-first so the page is never emptier than data allows.
    for day in reversed(selected):
        edition = load_edition(output_dir, day)
        if edition is None:
            continue
        for item in edition.ranked:
            add(item.item.id)
            if len(highlights) >= MAX_HIGHLIGHTS:
                break
        if len(highlights) >= MAX_HIGHLIGHTS:
            break

    return WeeklyReport(
        start=start,
        end=end,
        edition_dates=tuple(selected),
        total_items=total,
        unique_items=len(by_uid),
        trends=trends,
        liked_uids=liked,
        saved_uids=saved,
        highlights=tuple(highlights[:MAX_HIGHLIGHTS]),
    )
