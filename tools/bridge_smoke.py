"""Bridge smoke test: run the real template JS against a stub pywebview API.

Unit tests mock the bridge in Python, so a template/JS regression (dead
buttons, missing `bridged` class) can pass the suite and still break the
desktop app. This script loads a rendered digest in Chromium with a recording
stub for `window.pywebview.api`, fires `pywebviewready`, then clicks through
feedback, save, Ask, and the size dialog.

Usage (system Python with Playwright installed; not a project dependency):
    python tools/bridge_smoke.py [path/to/digest.html]

Exit codes: 0 = all checks pass, 1 = a check failed, 2 = environment problem.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

STUB_SCRIPT = """
window.__smokeCalls = [];
const rec = (name, args) => {
  window.__smokeCalls.push({ name, args });
};
window.pywebview = {
  api: {
    feedback: (uid, action) => { rec("feedback", [uid, action]); return Promise.resolve({ ok: true }); },
    toggle_save: (uid) => { rec("toggle_save", [uid]); return Promise.resolve({ ok: true, saved: true }); },
    undo_unsave: (uid) => { rec("undo_unsave", [uid]); return Promise.resolve({ ok: true }); },
    ratings: () => Promise.resolve({ ok: true, ratings: {} }),
    saved_items: () => Promise.resolve({ ok: true, items: [] }),
    ask: (uid, q) => { rec("ask", [uid, q]); return Promise.resolve("smoke answer"); },
    refresh: () => { rec("refresh", []); return Promise.resolve({ ok: true }); },
    localization_status: () => Promise.resolve({ state: "success" }),
    set_language: (lang) => { rec("set_language", [lang]); return Promise.resolve({ ok: true, spawned: false }); },
    settings: () => Promise.resolve({
      ok: true, size: 12, min: 1, max: 30, default: 12,
      current: 12, stored: 12, language: "vi",
      can_change: true, has_key: true, archived: false,
    }),
    apply_settings: (size, lang) => {
      rec("apply_settings", [size, lang]);
      return Promise.resolve({ ok: true, size, language: lang, spawned: false });
    },
    reset_settings: () => { rec("reset_settings", []); return Promise.resolve({ ok: true, size: 12, stored: null }); },
  },
};
"""


def main(argv: list[str]) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "playwright is not installed in this Python; install it or run "
            "with the Python that has it (no project dependency added)",
            file=sys.stderr,
        )
        return 2

    target = Path(argv[1]) if len(argv) > 1 else PROJECT_ROOT / "output" / "latest.html"
    if not target.is_file():
        print(f"digest not found: {target}", file=sys.stderr)
        return 2
    url = target.resolve().as_uri()

    failures: list[str] = []

    def check(label: str, condition: bool) -> None:
        print(f"{'PASS' if condition else 'FAIL'}  {label}")
        if not condition:
            failures.append(label)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 1200})
        page.add_init_script(STUB_SCRIPT)
        page.goto(url, wait_until="load")
        page.evaluate("window.dispatchEvent(new Event('pywebviewready'))")
        page.wait_for_timeout(300)

        check(
            "body becomes bridged after pywebviewready",
            page.evaluate("document.body.classList.contains('bridged')"),
        )

        card = page.locator("[data-uid]").first
        like = card.locator('[data-feedback$="|like"]')
        like.click()
        page.wait_for_function(
            """() => window.__smokeCalls.some(
              (c) => c.name === 'feedback' && c.args[1] === 'like')"""
        )
        check(
            "like button calls api.feedback and marks active",
            like.evaluate("el => el.classList.contains('active')"),
        )

        save = card.locator('[data-feedback$="|save"]')
        save.click()
        page.wait_for_function(
            """() => window.__smokeCalls.some(
              (c) => c.name === 'toggle_save')"""
        )
        check(
            "save button calls api.toggle_save and marks saved",
            save.evaluate("el => el.getAttribute('data-saved') === '1'"),
        )

        page.locator("details.ask").first.evaluate("el => { el.open = true; }")
        ask_input = page.locator(".ask-input").first
        ask_input.fill("smoke question")
        page.locator(".ask-btn").first.click()
        page.wait_for_function(
            """() => window.__smokeCalls.some((c) => c.name === 'ask')""",
            timeout=5000,
        )
        answer = page.locator(".ask-answer").first.inner_text()
        check(
            "ask button calls api.ask and renders the answer", "smoke answer" in answer
        )

        page.locator("#size-open").click()
        page.wait_for_selector("#size-modal:not([hidden])", timeout=5000)
        page.locator("#size-plus").click()
        page.locator("#size-apply").click()
        page.wait_for_function(
            """() => window.__smokeCalls.some(
              (c) => c.name === 'apply_settings' && c.args[0] === 13)""",
            timeout=5000,
        )
        check("size dialog steps 12 -> 13 and calls api.apply_settings(13, lang)", True)

        browser.close()

    if failures:
        print(f"\n{len(failures)} check(s) failed", file=sys.stderr)
        return 1
    print("\nbridge smoke: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
