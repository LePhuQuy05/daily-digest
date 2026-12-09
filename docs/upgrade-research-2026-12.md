# Nghiên cứu nâng cấp Daily AI Digest — 2026-12-09

**Câu hỏi:** Từ v0.2.1, nên nâng cấp cái gì tiếp theo, theo thứ tự nào?
**Phương pháp:** đối chiếu codebase hiện tại với roadmap cũ (`docs/feature-roadmap.md`,
2026-11-19) và nguồn chính chủ của các sản phẩm/dự án tương đương (Readwise docs,
Elicit blog, llama.cpp server README). Góc sáng tạo dùng đúng các khung đã dùng ở
roadmap cũ: phân loại ràng buộc, phủ định, và adjacent-possible.

## TL;DR — khuyến nghị thứ tự

1. **P0: Tìm kiếm kho lưu trữ** (`daily-digest search`) — điều kiện tiên quyết cũ
   (“≥10 ngày có sidecar”) nay đã đạt: **18 edition** trong `output/editions/`.
   Effort nhỏ, giá trị dùng hằng ngày, và là nền cho Ask-xuyên-kho + MCP sau này.
2. **P0: Smoke test bridge thật** — người dùng đã gặp nút chết trong app desktop;
   test hiện tại mock bridge nên không bắt được. Thêm kịch bản giả lập
   `pywebview.api` chạy qua JS thật (feedback/ask/size), không thêm dependency CI.
3. **P0: Vòng đo chất lượng writer/ranking** — chạy `tools/writer_eval.py` trên
   18 edition sẵn có, lập baseline, theo dõi drift theo tuần thay vì đoán.
4. **P1: Weekly review + trend** (gộp F6+F7) — edition Chủ nhật suy ra từ sidecar,
   không fetch mới: bài đã lưu chưa đọc, chủ đề lặp nhiều ngày, bài được thích nhất tuần.
5. **P1: Ask xuyên kho** — mở rộng Ask từ “một item” sang “cả kho đã tìm được” (dựa trên P0-1).
6. **P1: Local model cho việc rẻ** — embeddings/cluster/topic bằng model nhỏ qua
   llama.cpp; **không** dùng local model lớn cho writer (đã đo thực tế, xem dưới).
7. **P2:** audio overview (F3), MCP server trên archive (F11) khi search API ổn định.

Trang UI: hướng calm-magazine đã làm prototype và bị người dùng từ chối vì thay đổi
quá nhỏ so với bản cũ. Không đề xuất làm tiếp kiểu chỉnh spacing; nếu quay lại,
cần một thay đổi mang tính cấu trúc (typography-first) chứ không phải tinh chỉnh bề mặt.

## Hiện trạng thật (đối chiếu roadmap 11-19)

Đã ship từ roadmap cũ: F1 feedback loop (👍/👎/🔖 + “Nhìn lại”), F2 Ask từng item,
F4 `profile.md`, F5 mute/always rules, section briefs inline, ảnh thật có review,
magazine UI + print/responsive. Kiểm chứng trong README/code hiện tại
(`daily_digest/cli.py` chỉ có run/localize/demo/smoke/health/notify-test/
print-config/open/install-task/feedback/tray…).

Còn treo, đúng theo `docs/feature-roadmap.md`:

| Hạng mục | Trạng thái trong code |
|---|---|
| F3 Audio overview | Chưa có lệnh/nút audio |
| F6 Weekly review | Chưa có |
| F7 Trend detection | Mới có nhãn heuristic “trending” theo nguồn, chưa có phát hiện cụm chủ đề lặp |
| F8 Search archive | Chưa có lệnh `search`; rào cản “≥10 sidecar” đã vượt (18 file) |
| F9 Grouping theo chủ đề | Có một phần qua section brief, chưa phải grouped card |
| F11 MCP server | Chưa có |

Điểm yếu vận hành đã quan sát trực tiếp trong các phiên làm việc gần đây:

- **Bridge là bề mặt tin cậy thấp nhất:** người dùng báo nút like/dislike/lưu và
  nút đổi số lượng không hoạt động trong app. Unit test mock bridge + README tự
  thừa nhận “native toast/window behavior are not covered” (`README.md` mục
  Engineering decisions). Đây là rủi ro trust cao hơn bất kỳ tính năng mới nào.
- **LLM ranking ngẫu nhiên:** có lần run bị truncate → fallback heuristic 29/1/0;
  chất lượng phụ thuộc model/API từng ngày, chưa có baseline chất lượng theo thời gian.
- **Local LLM lớn không khả thi trên máy này:** Inkling-2-Mini UD-IQ3_XXS (11.7 GB)
  trên Intel Arc 140V đo được prompt ~1.4 tok/s, sinh ~8 tok/s và reasoning nằm ở
  `reasoning_content` trong khi app chỉ đọc `content` (trả rỗng). Model 26B không
  phải đường đi cho writer trên phần cứng này.

## Bằng chứng từ nguồn chính chủ

- **Tìm kiếm xuyên kho là năng lực nền tảng:** Readwise Reader tìm full-text trên
  toàn bộ library (title/author/toàn văn), có fallback on-device khi offline
  ([docs.readwise.io/reader/docs/faqs/searching](https://docs.readwise.io/reader/docs/faqs/searching)).
  Bài học cho bản local: sidecar JSON đã có đủ title/summary/why/refs — một index
  keyword thuần túy chạy ngay, không cần vector hay cloud.
- **Hồi sinh nội dung đã lưu là vòng giá trị chính:** Readwise Daily Review dùng
  spaced repetition để đưa highlight cũ trở lại đúng lúc, và Reader Daily Digest
  mở đầu bằng item mới rồi nối bằng item đã lưu
  ([readwise.io/read](https://readwise.io/read),
  [blog.readwise.io — next chapter of Reader](https://blog.readwise.io/the-next-chapter-of-reader-public-beta)).
  Áp vào digest: saved chưa đọc + bài hay trong tuần xứng đáng một bề mặt riêng
  (weekly review), thay vì chỉ nằm trong “Nhìn lại” 5 mục.
- **Routines — giữ cho kiến thức luôn mới nhất:** Elicit mô tả routine là việc lặp
  lại theo lịch: tìm bằng chứng mới, đánh giá thay đổi, cập nhật artifact, báo cáo
  khác biệt để duyệt ([elicit.com/blog/introducing-routines-research-that-keeps-working](https://elicit.com/blog/introducing-routines-research-that-keeps-working)).
  Áp vào digest: weekly review nên là *bản khác biệt của tuần* (chủ đề nổi lên,
  bài cũ được xác nhận/phủ định), không phải digest ngày thứ 7 lặp lại.
- **Local inference có đường đi đúng chuẩn:** llama.cpp server cung cấp
  OpenAI-compatible chat/embeddings, JSON-schema constrained generation,
  reranking và metrics endpoint ngay trong một binary
  ([github.com/ggml-org/llama.cpp — tools/server/README](https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md)).
  Nghĩa là nếu dùng local, dùng cho **embeddings/phân loại có schema**, không dùng
  cho writer tự do — và app đã nói chuyện OpenAI-compatible sẵn nên không cần sửa code.

## Góc nhìn sáng tạo: ràng buộc nào nên phá?

| Ràng buộc hiện tại | Loại | Phủ định → hướng nâng cấp |
|---|---|---|
| 1 user, Windows, chạy 09:00 | Cứng (định danh sản phẩm) | Giữ nguyên |
| Cần API key mới có LLM | Mềm | Local model nhỏ cho embeddings/cluster; API vẫn cho writer |
| Digest là file HTML của một ngày, hết ngày là cũ | Ẩn | **Archive query được** là sản phẩm thật; digest ngày chỉ là cửa ngõ |
| Ranking diễn ra một lần lúc 09:00 | Ẩn | Re-rank/re-surface theo feedback + thời gian (weekly) |
| Ask chỉ biết abstract của đúng item đó | Mềm | Ask xuyên kho dựa trên search (P0-1) |
| 30 item cố định mỗi ngày | Mềm | Giữ mặc định 30, nhưng weekly/trend là bề mặt dài hạn không bị ép 30/ngày |
| UI là một trang cuộn tuyến tính | Mềm | Đã thử calm prototype → quá gần bản cũ nên bị từ chối; chỉ quay lại khi có thay đổi cấu trúc typography |

## Lộ trình đề xuất

### P0 — làm ngay (nhỏ, đo được)

1. **`daily-digest search <query>` trên sidecars.** Index keyword trên
   title/summary/why/section/date của 18 edition; in kết quả kèm ngày + uid +
   đường dẫn mở digest. *Metric:* tìm lại 20 item đã biết trong <200 ms,
   không dependency mới. Đây là F8 đã bị hoãn đúng vì thiếu dữ liệu — nay đủ.
2. **Bridge smoke script.** Một script QA (ngoài CI hoặc CI không chặn) tiêm
   `pywebview.api` giả vào trang thật và bấm feedback/ask/size, khẳng định
   `body.bridged`, DOM và file ghi. *Metric:* bắt được lớp lỗi “nút chết” mà
   test mock hiện tại bỏ sót.
3. **Baseline chất lượng writer.** Chạy `tools/writer_eval.py --editions-dir
   output/editions`, lưu baseline, so mỗi tuần. *Metric:* coverage/fact-recall
   không tụt qua các lần đổi model/prompt; có số để quyết khi ranking truncate.

### P1 — giá trị cao, kế tiếp theo thứ tự

4. **Weekly review + trend từ sidecar.** Không fetch, không LLM hay LLM rẻ:
   saved chưa xử lý, chủ đề lặp ≥3 ngày (đếm trên why/summary), top liked trong
   tuần. Trình bày như “what changed this week” theo tinh thần Routines.
5. **Ask xuyên kho.** Kết quả search (P0-1) trở thành ngữ cảnh cho Ask; vẫn
   grounded (chỉ trả lời từ đoạn đã trích, dẫn nguồn item/ngày).
6. **Local embeddings cho cluster/trend.** Model nhỏ qua llama.cpp embeddings
   endpoint để gom chủ đề tốt hơn keyword; chỉ giữ nếu thắng keyword search
   trong thí nghiệm E4, ngược lại vẫn keyword.

### P2 — sau khi nền vững

7. **Audio overview (F3)** bằng SAPI offline — tiện ích tình huống, làm sau khi
   weekly/search ổn định.
8. **MCP server đọc archive** (F11) — chỉ khi search API đã ổn định; giá trị là
   cho agent khác tra cứu, không phải cho người đọc hằng ngày.
9. **UI redesign cấu trúc** — chỉ quay lại khi sẵn sàng thay đổi typography/layout
   thật; tinh chỉnh khoảng trắng đã bị thực tế từ chối.

## Thí nghiệm đo được (inner loop đề xuất)

| ID | Giả thuyết | Cách đo | Tiêu chí giết |
|---|---|---|---|
| E1 | Keyword search trên sidecar đủ cho nhu cầu tìm lại hằng ngày | 20 truy vấn đã biết (bài/tác giả/chủ đề), đo recall@10 + thời gian | Recall <80% hoặc cần vector mới giữ được |
| E2 | Chủ đề lặp được đếm bằng keyword/TF đủ chính xác cho weekly trend | Người dùng gắn nhãn tay 10 cụm trend/tuần, so với máy | Precision <70% → chuyển embeddings (E4) |
| E3 | Smoke giả lập bridge bắt được lỗi nút chết | Tiêm lỗi cố ý (bỏ `bridged`) và chạy script | Script xanh khi bridge hỏng = script vô dụng |
| E4 | Embeddings local thắng keyword ở cluster chủ đề | So hai cách trên E2 bằng cùng nhãn tay | Không thắng rõ rệt → giữ keyword, bỏ local |
| E5 | Baseline writer_eval phát hiện drift khi đổi model/prompt | Chạy baseline trước/sau một thay đổi prompt có kiểm soát | Không phân biệt được thay đổi tốt/xấu → sửa harness trước |

## Không nên làm

- **Thêm feed nữa:** đã có 31 feed; vấn đề là chọn lọc và hồi tưởng, không phải độ phủ.
- **Local model 26B cho writer trên Arc 140V:** đã đo, không khả thi trong budget 10 phút.
- **Viết lại Electron/cloud/multi-user:** phá định danh local-first đang hoạt động tốt.
- **Ảnh AI/UI hào nhoáng:** đã chốt out-of-scope từ magazine spec và prototype calm bị từ chối vì chưa đủ khác biệt — thêm nữa là lặp lại sai lầm.

## Nguồn

- Repo: `README.md`, `docs/feature-roadmap.md`, `daily_digest/cli.py`, `output/editions/` (18 sidecar).
- Readwise: https://docs.readwise.io/reader/docs/faqs/searching ; https://readwise.io/read
- Elicit: https://elicit.com/blog/introducing-routines-research-that-keeps-working
- llama.cpp: https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- Đo local Inkling-2-Mini trên máy này: prompt ~1.4 tok/s, sinh ~8 tok/s, `content` rỗng vì reasoning ở `reasoning_content` (thử nghiệm 2026-12-04, llama.cpp b12939).
