# Spec Delta: Calm Magazine UI

**Status:** proposed  
**Date:** 2026-12-09  
**Type:** delta spec for shipped `docs/spec/SPEC-magazine-ui.md` (V1, shipped in v0.2.0)  
**Baseline:** v0.2.1 (`28edeb4` hero-control fix)

## Objective

Trang hiện tại đã là editorial review nhưng vẫn ồn trong mắt người dùng: khối đen typographic ở hero, màu/badge tranh chấp, nhịp khối chật. Delta này đổi toàn bộ trang sang **magazine biên tập điềm tĩnh** kiểu Economist/New Yorker: chữ là nhân vật chính, rule mảnh, khoảng trắng lớn, ảnh thật nhỏ và yên tĩnh.

Lần thay đổi này làm **prototype trước để người dùng xem và duyệt bằng mắt**, rồi mới áp dụng chính thức. Mức thưa/dày cụ thể chốt qua prototype, không khóa cứng bằng pixel trong spec.

**User:** người đọc cá nhân, mở digest trên app desktop mỗi ngày.  
**Why now:** người dùng xác nhận sau v0.2.1 rằng toàn trang “vẫn còn xấu” và yêu cầu hướng điềm tĩnh; khối đen hero được xác nhận **bỏ luôn**.

## Assumptions

1. Đây là một capability duy nhất: **cách trình bày** của digest hiện có. Không đổi pipeline, ranking, data model, `digest_data`, feedback, Ask, saved/pinned, localize.
2. Giữ wordmark, bộ màu hue hiện có (crimson + 3 section colors), font offline, 30 item, tối đa 6 ảnh thật, vi/en/ja, dark/responsive/print.
3. Không thêm dependency, framework JS, build step hay ảnh AI/giả.
4. Mọi invariant hành vi của SPEC V1 (một occurrence/item, 3 feedback + Ask/item, refs inline đủ uid, old-snapshot fallback) tiếp tục đúng; delta này chỉ đổi **trình bày**.
5. Prototype dùng lại edition thật đã render (re-render từ sidecar + ảnh trích từ HTML như các lần QA trước), không chạy lại LLM/pipeline.

> Nếu assumption 2 (giữ hue/wordmark) sai, cần sửa delta trước khi plan. Các điểm còn mở nằm ở Open Questions.

## Current Behavior

Theo SPEC V1 đã ship:

- Hero không ảnh mạnh dùng **typographic plate nền ink tối** (`story--typographic`, `background: var(--ink)`), label section nằm trên nền tối.
- Hero có OG landscape dùng cover wash 70% (`story--cover`).
- Figure arXiv là plate 4:3; section color chỉ ở rule/số/label; brief inline 800–1.200 ký tự; Research/Tech/Tools layout riêng.
- v0.2.1 đã sửa controls trong hero tối thành ghost buttons, nên phần nút không còn là vấn đề — vấn đề còn lại là **tổng thể trang chưa đủ calm**.

## New Behavior

### N1. Hero trên nền giấy, không khối màu lớn

- Bỏ filled dark panel của `story--typographic` ở cả hai theme: hero nằm trên nền giấy của trang (`--paper`), headline serif khổ lớn là điểm nhấn đầu tiên, section label nhỏ phía trên, một rule mảnh phân tách.
- Không còn “một khối màu lớn” trên trang. Crimson chỉ xuất hiện ở kicker/link/focus như accent tiết kiệm, không làm background cho khối nội dung.
- Hero OG/photo: **đề xuất** đặt ảnh thành photo plate yên tĩnh dưới headline (16:10, caption mảnh, không wash, không chữ đè ảnh) thay cho cover wash. Chốt ở Open Questions trước khi plan.

### N2. Ảnh nhỏ và yên tĩnh

- OG/photo: plate tối đa tỉ lệ 16:10, không full-bleed, không overlay type.
- Figure arXiv: giữ plate 4:3 `object-fit: contain` nhưng giảm diện tích hiển thị (max-height thấp hơn hiện tại, caption 10.5–11px, nền paper-warm, border mảnh).
- Ảnh vẫn có `alt`, `width`, `height`; vẫn tối đa 6 ảnh; print vẫn không ảnh.
- Không dùng logo/brand graphic làm hero như V1.

### N3. Calm bằng khoảng trắng và nhịp chữ

- Tăng khoảng thở ở các seam chính: dưới masthead/top fold, giữa các section, trong section head và quanh brief. Giá trị cụ thể (spacing tokens) chốt qua prototype screenshots ở 1280 và 320.
- Giảm ồn thị giác còn lại: bỏ fill cho badge/tag nếu có, section color chỉ còn rule 2px/số/label như V1, giảm tương phản thừa của dashed borders và button chrome trong hero theo đúng hướng ghost đã làm ở v0.2.1.
- Measure của brief/summary giữ 45–75ch như V1; độ dài trang có thể tăng — chấp nhận được trong prototype để người dùng đánh giá.

### N4. Giữ nguyên layout logic đã ship

- Top fold hero + Most Read 5 link, secondary feature dưới fold, Research lead+briefs+more 3 cột, Tech 2 feature+list, Tools index 3 cột: **không đổi partition/logic**, chỉ đổi treatment thị giác. Nếu prototype cho thấy một layout cụ thể vẫn gây ồn, ghi nhận thành delta follow-up riêng thay vì mở rộng delta này.

## Commands

Prototype / QA (không tốn LLM call):

```powershell
uv run daily-digest demo --no-open
# Re-render edition thật + screenshot light/dark ở output/qa/ (script tạm, không commit)
uv run pytest -o addopts='' -p no:cacheprovider -q tests/test_ui_tokens.py tests/test_cover_hero.py tests/test_news_layout.py tests/test_render_images.py
```

Khi áp dụng chính thức:

```powershell
uv run pytest -o addopts='' -p no:cacheprovider -q
uv build
uv run daily-digest demo --no-open
uv run daily-digest run --force --date <YYYY-MM-DD> --no-notify
gh run watch
```

## Project Structure

- `templates/newsroom.css.j2` → tokens/spacing/image/control treatments (thay đổi chính).
- `templates/partials/_story.html.j2` → có thể bỏ `story--typographic` class nếu không còn panel; chỉ khi cần cho treatment mới.
- `templates/digest.html.j2` → chỉ khi hero markup cần đổi để bỏ cover/typographic variant.
- `tests/test_ui_tokens.py`, `tests/test_cover_hero.py`, `tests/test_news_layout.py`, `tests/test_render_images.py` → CSS/markup contracts mới.
- `docs/spec/SPEC-magazine-ui.md` → không sửa trong lúc delta ở trạng thái proposed; sau khi ship mới fold kết quả vào.

## Testing Strategy

- Kế thừa toàn bộ suite hiện tại (575 tests): hành vi không được regress, không sửa test để xanh trừ khi test khóa treatment cũ đã bị thay bằng delta này (phải nêu rõ lý do).
- Thêm/khớp CSS contract tests: không filled hero panel ở cả hai theme; ảnh plate bị giới hạn kích thước; controls trên hero dùng tông giấy.
- Visual QA bắt buộc: screenshots prototype light + dark (1280) và 320 cho người dùng duyệt trước khi áp dụng chính thức; print A4 vẫn ≤6 trang và không ảnh.

## Boundaries

- **Always:** prototype screenshots trình người dùng duyệt trước khi đổi template chính thức; giữ 30 item/6 ảnh/feedback/Ask; chạy test mục tiêu trước khi commit; dark mode đối xứng bằng tokens `--paper/--ink`, không hard-code một theme.
- **Ask first:** giữ hay bỏ hẳn cover treatment cho OG hero; đổi mục tiêu ≤6 trang A4; đổi partition/layout logic của section; đổi hue wordmark/palette.
- **Never:** thêm dependency hoặc ảnh AI/giả; giảm số item; đổi ranking/data/feedback semantics; xóa hết ảnh thật; sửa SPEC V1 thay vì delta này.

## Success Criteria

- [ ] Không còn khối nền tối lớn cho hero ở light hay dark theme (CSS contract + screenshot).
- [ ] First viewport có headline là điểm nhấn chính; Most Read vẫn 5 link, không ảnh/feedback.
- [ ] Ảnh OG/figure là plate nhỏ yên tĩnh có caption, vẫn có alt/width/height, tối đa 6 ảnh.
- [ ] Spacing cụ thể ở prototype được người dùng duyệt bằng mắt trước khi áp dụng chính thức.
- [ ] 30 item một occurrence/item; 3 feedback + Ask mỗi item trong app; section briefs đủ refs inline.
- [ ] 320/768/1024/1440 không tràn ngang; dark contrast đạt; print ≤6 trang A4, không ảnh/màu.
- [ ] Full suite xanh, `uv build` pass, demo exit 0, CI xanh. Không giảm test count.

## Out of Scope (Deferred)

- Đổi wordmark, hue palette hay font — giữ định danh hiện tại.
- Pagination/giảm số item — giữ 30.
- Đổi section layout partition/logic — chỉ cân nhắc như delta riêng nếu prototype kết luận.
- Thêm Playwright/browser-test dependency vào project — QA bằng screenshot ngoài như hiện tại.

## Open Questions

1. **OG hero:** ảnh thành photo plate dưới headline (đề xuất trong N1), hay giữ cover wash nhưng làm nhẹ hơn?
2. **Spacing scale:** spec không khóa pixel; chốt qua prototype. Mốc khởi điểm đề xuất: tăng đáng kể khoảng cách giữa các section và dưới top fold, giữ measure 45–75ch cho brief/summary.
3. **Dark theme:** hero dùng nền `--paper` tối tự nhiên của trang (không panel) — xác nhận hướng này khi duyệt prototype.

## Approval

Delta cần được duyệt trước khi plan/tasks. Prototype screenshots là cổng phê duyệt thị giác trước khi áp dụng chính thức.  
**Approve / request changes?**
