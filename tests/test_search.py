"""Archive search over saved edition sidecars (P0-1)."""

from __future__ import annotations

import argparse
import json

from helpers import make_config, make_item

from daily_digest.archive import search_archive
from daily_digest.cli import build_parser, cmd_search
from daily_digest.edition import Edition, save_edition
from daily_digest.model import RankedItem


def _ranked(uid, title, section="papers", why="", summary="llm summary"):
    return RankedItem(
        item=make_item(
            id=uid,
            title=title,
            url=f"https://example.test/{uid}",
            source="arxiv",
            summary=f"abstract {uid}",
        ),
        why=why,
        section=section,  # type: ignore[arg-type]
        llm_summary=summary,
    )


def _save(tmp_path, date, items):
    config = make_config(tmp_path)
    edition = Edition(
        date=date,
        locale="vi",
        ranked=tuple(items),
        mode="llm",
        model_name="test",
        requested_count=len(items),
    )
    save_edition(edition, config.output_dir)
    return config


def _fixtures(tmp_path):
    _save(
        tmp_path,
        "2026-11-21",
        [
            _ranked("arxiv:1", "Quantization for LLM serving", why="very relevant"),
            _ranked("arxiv:2", "Cooking recipes", section="tech_news"),
        ],
    )
    _save(
        tmp_path,
        "2026-11-23",
        [
            _ranked(
                "hn:3",
                "Serving notes",
                section="tech_news",
                why="quantization cuts memory",
            ),
            _ranked("hn:4", "Agent loops", section="tools_releases"),
        ],
    )
    return make_config(tmp_path)


def test_search_ranks_title_matches_first(tmp_path):
    config = _fixtures(tmp_path)
    hits = search_archive(config.output_dir, "QUANTIZATION")

    assert [hit.uid for hit in hits] == ["arxiv:1", "hn:3"]
    assert hits[0].date == "2026-11-21"
    assert hits[0].title == "Quantization for LLM serving"
    assert all(hit.score > 0 for hit in hits)


def test_search_filters_by_section_and_limit(tmp_path):
    config = _fixtures(tmp_path)
    hits = search_archive(
        config.output_dir, "quantization", section="tech_news", limit=1
    )

    assert [hit.uid for hit in hits] == ["hn:3"]


def test_search_since_excludes_older_editions(tmp_path):
    config = _fixtures(tmp_path)
    hits = search_archive(config.output_dir, "quantization", since="2026-11-22")

    assert [hit.uid for hit in hits] == ["hn:3"]


def test_search_empty_query_and_no_match(tmp_path):
    config = _fixtures(tmp_path)
    assert search_archive(config.output_dir, "") == []
    assert search_archive(config.output_dir, "no-such-term") == []


def test_search_cli_prints_hits(tmp_path, capsys):
    config = _fixtures(tmp_path)
    args = argparse.Namespace(
        query=["quantization"], limit=20, section=None, since=None, json=False
    )

    assert cmd_search(config, args) == 0
    out = capsys.readouterr().out
    assert "Quantization for LLM serving" in out
    assert "2026-11-21" in out


def test_search_cli_json_output(tmp_path, capsys):
    config = _fixtures(tmp_path)
    args = argparse.Namespace(
        query=["quantization"], limit=20, section=None, since=None, json=True
    )

    assert cmd_search(config, args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [row["uid"] for row in payload] == ["arxiv:1", "hn:3"]
    assert payload[0]["url"] == "https://example.test/arxiv:1"


def test_search_parser_accepts_query_and_options():
    args = build_parser().parse_args(
        ["search", "quantization", "serving", "--limit", "5"]
    )

    assert args.command == "search"
    assert args.query == ["quantization", "serving"]
    assert args.limit == 5
