"""Weekly review + trend detection from archived editions (P1)."""

from __future__ import annotations

import argparse
import json

from helpers import make_config, make_item

from daily_digest.cli import build_parser, cmd_weekly
from daily_digest.edition import Edition, save_edition
from daily_digest.model import RankedItem
from daily_digest.weekly import build_weekly_report


def _ranked(uid, title, section="papers", why="", citations=None):
    item = make_item(
        id=uid,
        title=title,
        url=f"https://example.test/{uid}",
        source="arxiv",
        summary=f"abstract {uid}",
    )
    if citations is not None:
        import dataclasses

        item = dataclasses.replace(item, citations=citations)
    return RankedItem(
        item=item,
        why=why,
        section=section,  # type: ignore[arg-type]
        llm_summary=f"summary {uid}",
    )


def _save(config, date, items):
    edition = Edition(
        date=date,
        locale="vi",
        ranked=tuple(items),
        mode="llm",
        model_name="test",
        requested_count=len(items),
    )
    save_edition(edition, config.output_dir)


def _fixtures(tmp_path):
    config = make_config(tmp_path)
    _save(
        config,
        "2026-11-21",
        [
            _ranked(
                "arxiv:1", "Quantization serving notes", why="quantization cuts memory"
            ),
            _ranked("arxiv:2", "Cooking recipes", section="tech_news"),
        ],
    )
    _save(
        config,
        "2026-11-23",
        [
            _ranked(
                "arxiv:3", "Agent loops with quantization", why="serve agents cheaper"
            ),
            _ranked("hn:4", "Old liked paper", citations=50),
        ],
    )
    _save(
        config,
        "2026-11-25",
        [
            _ranked(
                "arxiv:5", "Quantization for agents", why="quantization everywhere"
            ),
            _ranked("hn:6", "Fresh paper", citations=5),
        ],
    )
    signals = [
        {
            "ts": "2026-11-24T09:00:00",
            "date": "2026-11-24",
            "uid": "hn:4",
            "action": "like",
            "snapshot": {"uid": "hn:4", "title": "Old liked paper"},
        },
        {
            "ts": "2026-11-24T09:01:00",
            "date": "2026-11-24",
            "uid": "arxiv:5",
            "action": "save",
            "snapshot": {"uid": "arxiv:5", "title": "Quantization for agents"},
        },
    ]
    config.feedback_path.parent.mkdir(parents=True, exist_ok=True)
    config.feedback_path.write_text(
        "".join(json.dumps(s) + "\n" for s in signals), encoding="utf-8"
    )
    return config


def test_weekly_report_detects_recurring_topics(tmp_path):
    config = _fixtures(tmp_path)
    report = build_weekly_report(
        config.output_dir, config.feedback_path, end_date="2026-11-25", days=7
    )

    assert report.edition_dates == ("2026-11-21", "2026-11-23", "2026-11-25")
    assert report.total_items == 6
    top = report.trends[0]
    assert top.token == "quantization"
    assert top.days == 3
    assert top.mentions == 3


def test_weekly_highlights_put_liked_and_saved_first(tmp_path):
    config = _fixtures(tmp_path)
    report = build_weekly_report(
        config.output_dir, config.feedback_path, end_date="2026-11-25", days=7
    )

    uids = [item.item.id for item in report.highlights]
    assert uids[0] == "hn:4"  # liked
    assert "arxiv:5" in uids  # saved (and highly cited trend item)
    assert len(uids) == len(set(uids))
    assert report.liked_uids == ("hn:4",)
    assert report.saved_uids == ("arxiv:5",)


def test_weekly_respects_window(tmp_path):
    config = _fixtures(tmp_path)
    report = build_weekly_report(
        config.output_dir, config.feedback_path, end_date="2026-11-25", days=3
    )

    assert report.edition_dates == ("2026-11-23", "2026-11-25")
    by_token = {trend.token: trend for trend in report.trends}
    assert by_token["quantization"].days == 2


def test_weekly_cli_text_and_json(tmp_path, capsys):
    config = _fixtures(tmp_path)
    args = argparse.Namespace(days=7, end="2026-11-25", json=False, write=False)
    assert cmd_weekly(config, args) == 0
    out = capsys.readouterr().out
    assert "quantization" in out
    assert "2026-11-21" in out

    args.json = True
    assert cmd_weekly(config, args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["edition_dates"] == ["2026-11-21", "2026-11-23", "2026-11-25"]
    assert payload["trends"][0]["token"] == "quantization"
    assert payload["highlights"][0]["uid"] == "hn:4"


def test_weekly_cli_write_html(tmp_path, capsys):
    config = _fixtures(tmp_path)
    args = argparse.Namespace(days=7, end="2026-11-25", json=False, write=True)
    assert cmd_weekly(config, args) == 0

    path = config.output_dir / "weekly-2026-11-25.html"
    assert path.is_file()
    html = path.read_text(encoding="utf-8")
    assert "Old liked paper" in html
    assert "Quantization for agents" in html


def test_weekly_parser_defaults():
    args = build_parser().parse_args(["weekly"])
    assert args.command == "weekly"
    assert args.days == 7
    assert args.write is False
