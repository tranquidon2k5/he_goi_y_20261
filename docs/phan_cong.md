# Phân công: hiểu lại dự án và trả lời góp ý

Ngày lập: 06/12/2026. Ba người, ba mảng: **Dữ liệu**, **Mô hình**, **UI**.
Mỗi người phải tự trả lời được các câu hỏi của mảng mình khi bị hỏi trực tiếp, kèm chỉ ra dòng code.

Góp ý cần xử lý: 12 câu trong sổ (ảnh chụp), cộng 4 ý bổ sung:
- (a) thêm ví dụ input / output cụ thể;
- (b) chỉ rõ chỗ nào train, chỗ nào frozen;
- (c) sửa trang chủ thành 2 phần: "Vì bạn đã xem" và "Thể loại bạn thích";
- (d) giải thích rõ vì sao sửa kiến trúc như vậy (v1 → v2).

Phạm vi được phép: **sửa lại UI**, và **có thể sửa lại cả mô hình đề xuất** nếu có cải tiến đủ căn cứ.

Mỗi người có hai loại việc (mục 6):
- **Phải hiểu được:** kiến thức tự trình bày được, không cần nhìn tài liệu.
- **Phải làm:** sản phẩm nộp kèm tiêu chí xong.

---

## 1. Dự án đang ở đâu

```
MovieLens 32M ──ml/data.py──► bộ dữ liệu đóng băng ──ml/train.py──► 8 mô hình, tune, test ──► docs/experiments.md
(rating ≥ 4, từ 2020)          (chuỗi phim theo thời gian,          (Colab T4)
                                đặc trưng nội dung 326 chiều)
                                                       │ ml/export.py + scripts/register_model.py
                                                       ▼
Web Next.js (web/) ◄── API FastAPI (backend/app) ◄── app/recsys/seqrec.py (đề xuất v2, suy luận CPU)
                                │
                                └─ trang Lab: fine-tune trên CPU (ml/finetune.py) + cổng đánh giá + rollback
```

- **Mô hình đang chạy trong app:** đề xuất v2 = gSASRec + đặc trưng nội dung ghép bằng cổng, khởi tạo ấm từ gSASRec.
- **Kết quả:** v2 ngang gSASRec về NDCG@10 (0,0448 so với 0,0422, p = 0,11); độ phủ danh mục cao hơn hẳn (0,272 so với 0,172).
  Khi thêm xếp hạng lại theo độ phổ biến gần đây, v2 vượt gSASRec có ý nghĩa thống kê (0,0554, p < 0,001).
- **Đọc trước tiên (cả 3 người):** [README.md](../README.md), [docs/experiments.md](experiments.md) mục Tóm tắt và mục 6.

---

## 2. Ví dụ input / output thật (góp ý a)

Chạy checkpoint `backend/artifacts/proposed-v2` trên tập test (người dùng MovieLens số 247 và 735).

**Input:** chuỗi phim người dùng đã thích (chấm ≥ 4 sao), xếp theo thời gian, tối đa 100 phim gần nhất. Dưới đây là 8 phim cuối.
**Output:** điểm cho cả 9.693 phim trong danh mục; bỏ các phim đã có trong lịch sử, lấy 10 phim điểm cao nhất.

| Input của người dùng 735 (8 phim cuối, cũ → mới) | Output top-10 |
| --- | --- |
| Rogue One (2016) · Ready Player One · Deadpool 2 (2018) · Game Night (2018) · Free Guy (2020) · Extraction (2020) · Jojo Rabbit (2019) · Ratatouille (2007) | 1. **Spider-Man: Into the Spider-Verse** ✔ · 2. Spider-Man: Far from Home · 3. Guardians of the Galaxy · 4. Spider-Man: No Way Home · 5. Deadpool · 6. The Martian · 7. The Avengers · 8. Ford v. Ferrari · 9. Interstellar · 10. Thor: Ragnarok |

Phim người dùng 735 thực sự xem kế tiếp: Spider-Verse, mô hình xếp hạng 1.
Với người dùng 247 (lịch sử hỗn hợp: Pinocchio 2022, The Thing, E.T., Catch Me If You Can…), phim thực tế là Ferris Bueller's Day Off, mô hình xếp hạng 8.

**Lưu ý khi trình bày:**
- Hai ví dụ này được **chọn** trong số các ca đoán trúng. NDCG@10 trung bình chỉ 0,045, nghĩa là phần lớn các ca không trúng top-10. Cần trình bày thêm một ca trượt.
- "Đoán xác suất": mô hình học bằng gBCE, nên điểm của mỗi phim là một logit, chưa phải xác suất đã hiệu chỉnh. Softmax trên toàn danh mục chỉ cho ra con số tương đối: phim hạng 1 ≈ 0,02, phim hạng 10 ≈ 0,01.
- Script tạo ví dụ: Người 2 đưa vào `backend/ml/` (xem việc M1).

---

## 3. Mười hai câu hỏi: ai trả lời, hiện trạng, còn thiếu gì

Cột "Hiện trạng" là câu trả lời rút ra từ code hiện tại. Người phụ trách phải tự kiểm lại và trình bày được bằng lời của mình.

| # | Câu hỏi | Ai | Hiện trạng | Còn thiếu |
| --- | --- | --- | --- | --- |
| 1 | Code crawl ở đâu, crawl thế nào? | Dữ liệu | **Không có crawler.** Dữ liệu tải nguyên gói ML-32M từ GroupLens. Thông tin phim (poster, mô tả, trailer) lấy qua **API TMDB**: [scripts/enrich_tmdb.py](../backend/scripts/enrich_tmdb.py). **Đã chạy** (kiểm 06/12 trong `backend/cinerec.db`): 27.591 phim có mô tả, 27.586 có poster, 23.453 có trailer; phủ 9.546/9.693 phim trong từ điển mô hình. | Ghi lại cách chạy, số liệu phủ, giới hạn tốc độ API. Chuẩn bị câu trả lời "vì sao dùng API, không crawl" (điều khoản sử dụng, dữ liệu ổn định). |
| 2 | Có dùng timestamp không? Sao không dùng? | Dữ liệu + Mô hình | Timestamp **có dùng** để (1) xếp thứ tự chuỗi, (2) chia train/val/test theo mốc thời gian toàn cục, (3) chỉ lấy tag trước mốc val, (4) xếp hạng lại theo số tương tác trong 30 ngày gần nhất. **Bên trong mô hình thì không dùng**: mô hình chỉ biết thứ tự (embedding vị trí), không biết khoảng cách thời gian giữa hai phim. | Mô hình: giải thích vì sao (SASRec gốc chỉ dùng thứ tự; lựa chọn có dùng thời gian là TiSASRec), nêu là hướng mở rộng. Nếu còn thời gian thì thử. |
| 3 | Input / output? Thế nào là "đã thích"? | Mô hình | Xem mục 2. "Đã thích" lúc huấn luyện = **rating ≥ 4,0** ([ml/data.py](../backend/ml/data.py), `positive=4.0`). | Đưa ví dụ ở mục 2 vào slide. |
| 4 | Vậy rating không dùng à? | Dữ liệu | Rating chỉ dùng để **cắt ngưỡng**: ≥ 4 thành tương tác dương; < 4 **bị bỏ**, không được dùng làm tín hiệu âm. Mẫu âm lấy ngẫu nhiên. | Chuẩn bị lý do (PRD chọn hướng tuần tự, dự đoán phim kế tiếp, không dự đoán số sao). Đếm xem bao nhiêu % rating bị bỏ. Thử ngưỡng 3,5 nếu kịp. |
| 5 | Đặc trưng thêm cụ thể là gì? Xung đột hay bổ trợ? | Mô hình (Dữ liệu cung cấp số liệu) | 326 chiều = 19 thể loại multi-hot + 7 thập niên one-hot + TF-IDF của 300 tag phổ biến nhất. **Bổ trợ**, có số liệu: ablation 2 → 3 tăng NDCG@10 0,0220 → 0,0330 (p < 0,001). Trong v2, giá trị cổng trung bình **g ≈ 0,93**: mô hình dựa 93% vào embedding ID, 7% vào nội dung. Riêng phim mới (chưa có embedding ID) thì dựa hoàn toàn vào nội dung. | Vẽ phân bố g theo độ phổ biến của phim. Kỳ vọng: phim ít tương tác thì g nhỏ hơn. Nếu đúng như vậy, đây là bằng chứng "bổ trợ". |
| 6 | Vì sao dùng công thức r = g ⊙ e + (1 − g) ⊙ c? | Mô hình | Code: [ml/models.py](../backend/ml/models.py) `item_repr`, với `g = sigmoid(W·[e; c] + b)` tính riêng cho từng chiều. Xem mục 5 (góp ý d). | Sơ đồ + lời giải thích. |
| 7 | Ý nghĩa các độ đo? | Mô hình | NDCG@10, Recall@10/20, MRR, độ phủ, độ đa dạng, độ mới ([docs/experiments.md](experiments.md) mục 2). | Mỗi độ đo: 1 câu định nghĩa + 1 ví dụ số với một người dùng ("phim đúng ở hạng 3 → NDCG = 1/log₂4 = 0,5"). |
| 8 | Tập test thiết kế thế nào? Có OOD chưa? | Dữ liệu | Chia theo **mốc thời gian toàn cục**: 5% tương tác cuối là test (từ 29/07/2023). Mỗi người dùng 1 phim đích (phim dương đầu tiên trong cửa sổ test), xếp hạng trên toàn bộ danh mục. Có **một kiểm tra gần OOD**: lát cắt 2017–2019 giữ nguyên siêu tham số. | Nói rõ: lát cắt 2017–2019 vẫn cùng nguồn MovieLens nên chưa phải OOD thật. Có thể bổ sung: tập người dùng mới (lịch sử 1–5), tập phim đuôi dài (đã có ở mục 5.4 của báo cáo, cần trình bày lại), tập phim mới thêm vào kho. |
| 9 | Cái nào train, cái nào frozen? | Mô hình | Xem mục 4 (góp ý b). | Bảng ở mục 4 vào slide. |
| 10 | Thể hiện model tốt hơn bằng hình thay vì chỉ con số? | UI (Mô hình cung cấp số liệu) | Hiện chỉ có bảng số và sơ đồ kiến trúc (`docs/figures/`). | Biểu đồ: xem việc U3. |
| 11 | Tần suất cập nhật model? | UI (trang Lab) + Mô hình | 3 mức: (1) tức thời: mỗi tương tác mới đổi chuỗi đầu vào, không học lại; (2) fine-tune: **bấm tay** ở trang Lab, 2 epoch, khoảng 74 giây trên CPU, có cổng đánh giá; (3) huấn luyện lại toàn bộ: offline trên GPU. **Chưa có lịch tự động.** | Chốt một quy tắc, ví dụ fine-tune khi có ≥ N tương tác mới hoặc mỗi đêm, rồi cài lịch. Trình bày dựa trên số liệu phát lại luồng (+12% NDCG@10 khi cập nhật, báo cáo mục 5.5). |
| 12 | "Đã xem" và rating liên quan thế nào? | Dữ liệu + UI | Trong app ([seqrec.py](../backend/app/recsys/seqrec.py) `_sequence`): nếu có rating thì rating quyết định (≥ 4 là dương). Nếu không có rating thì "đã xem" và "xem sau" **cũng tính là dương**. Fine-tune ở Lab dùng cùng quy tắc này (`export_positives` trong [lab.py](../backend/app/routers/lab.py)). **Không khớp với lần huấn luyện gốc**: dữ liệu MovieLens chỉ có rating, không có "đã xem". Ngoài ra sự kiện `watch` được tính là dương nhưng web **không bao giờ gửi** sự kiện này. | Cả nhóm chốt một định nghĩa thống nhất: "đã xem" chưa chấm thì có tính là thích không. Sửa code cho khớp và ghi vào báo cáo. |

---

## 4. Chỗ nào train, chỗ nào frozen (góp ý b)

**Lưu ý:** trong code hiện tại **không có tầng nào bị đóng băng** khi huấn luyện v2. Không có dòng `requires_grad = False` nào; khởi tạo ấm chỉ là chép trọng số rồi tiếp tục học toàn bộ.
Phải nói đúng như vậy. Nếu muốn có phần frozen thật thì cần chạy thêm thí nghiệm (việc M4).

| Thành phần ([ml/models.py](../backend/ml/models.py)) | Kích thước | Huấn luyện v2 | Fine-tune ở Lab | Phục vụ trong app |
| --- | --- | --- | --- | --- |
| Vector nội dung `features` (thể loại, thập niên, TF-IDF tag) | 9.693 × 326 | **Cố định**: tính sẵn trong `ml/data.py`, là buffer, không phải tham số | Cố định; phim mới được nối thêm hàng | Cố định |
| Embedding ID phim `item` | 9.695 × 64 | **Train**, khởi tạo từ gSASRec | Train; phim mới khởi tạo bằng 0 | Frozen |
| Embedding vị trí `pos` | 100 × 64 | **Train**, khởi tạo từ gSASRec | Train | Frozen |
| 2 block Transformer + LayerNorm | | **Train**, khởi tạo từ gSASRec | Train | Frozen |
| Chiếu nội dung `proj` (326 → 64) | | **Train từ đầu** | Train | Frozen |
| Cổng `gate` (128 → 64) | | **Train từ đầu**, bias khởi tạo 8, tức g ≈ 1 lúc đầu | Train | Frozen |
| Embedding người dùng | **không có** | Người dùng = vector tính từ chuỗi phim qua Transformer | | Tính lại mỗi lần gọi |

Fine-tune ở Lab: AdamW trên `model.parameters()` (toàn bộ), learning rate = lr gốc × 0,3, 2 epoch, trộn dữ liệu app với 3.000 người dùng MovieLens cũ để tránh quên ([ml/finetune.py](../backend/ml/finetune.py) `train_steps`).

---

## 5. Vì sao sửa kiến trúc v1 → v2 (góp ý d)

Mỗi thay đổi của v2 đều xuất phát từ một con số trong ablation của v1, đo trên validation. Bảng dưới đây dùng số test, theo báo cáo mục 5.2.

| Thay đổi | Bằng chứng | Kết luận |
| --- | --- | --- |
| Bỏ sampled softmax, dùng **gBCE** | SASRec BCE 0,0344 → thêm sampled softmax còn 0,0220 (giảm, p < 0,001). gSASRec (gBCE) cao nhất mọi metric: 0,0422 | Hàm mất mát là yếu tố ảnh hưởng lớn nhất, nên lấy gSASRec làm nền |
| **Giữ** đặc trưng nội dung | 0,0220 → 0,0330 (tăng, p < 0,001); giúp phim độ phổ biến trung bình | Thành phần riêng của nhóm có tác dụng rõ nhất, nên giữ |
| **Bỏ** học tương phản (λ = 0) | 0,0330 → 0,0223 khi thêm CL, cả khi tune riêng lẫn khi giữ nguyên cấu hình. Ở v2, tune tự chọn λ = 0 | CL đổi độ chính xác lấy độ phủ, không đáng |
| Ghép bằng **cổng** thay vì cộng | Phép cộng e + c ép mọi phim dùng nội dung với cùng một liều lượng. Cổng cho từng phim, từng chiều tự chọn: phim nhiều tương tác dựa vào e (học từ hành vi), phim mới hoặc ít tương tác dựa vào c. Phim mới có e = 0 nên r = (1 − g)·c, vẫn xếp hạng được | Giải quyết cold-start phía phim mà không làm hỏng phim phổ biến |
| **Khởi tạo ấm** từ gSASRec, bias cổng = 8 | Lúc bắt đầu g ≈ 0,9997, nên v2 trùng gSASRec (epoch 0: val 0,0470). Sau đó chỉ học thêm phần nội dung | Đảm bảo trên validation v2 không kém nền; tiết kiệm ngân sách tune |

**Phải nói rõ:** v2 được thiết kế **sau khi đã xem kết quả test của v1**. Cách nhóm hạn chế việc chọn theo test: mọi lựa chọn chỉ dựa trên validation, và v2 được kiểm lại trên lát cắt 2017–2019 chưa dùng tới. Ở lát cắt đó v2 thấp hơn gSASRec một chút (p = 0,052). Vì vậy kết luận trung thực là **"ngang gSASRec, rộng hơn về độ phủ"**, không phải "tốt hơn".

---

## 6. Phân công

### Người 1: Dữ liệu

**Mục tiêu:** hiểu và trình bày được dữ liệu từ đâu đến, được thu thập từ người dùng thế nào, đi qua những bước xử lý nào, và mỗi trường được dùng vào việc gì.
**Câu hỏi phụ trách:** 1, 2 (phần pipeline), 4, 8, 12.
**Đọc:** [ml/data.py](../backend/ml/data.py), [scripts/load_movielens.py](../backend/scripts/load_movielens.py), [scripts/enrich_tmdb.py](../backend/scripts/enrich_tmdb.py), [scripts/export_training.py](../backend/scripts/export_training.py), [app/models.py](../backend/app/models.py), [app/routers/interactions.py](../backend/app/routers/interactions.py), [app/routers/events.py](../backend/app/routers/events.py), [web/src/lib/events.ts](../web/src/lib/events.ts), [app/stats.py](../backend/app/stats.py), `export_positives` trong [app/routers/lab.py](../backend/app/routers/lab.py).

#### Phải hiểu được

**1. Dữ liệu đầu vào lấy từ đâu**

| Nguồn | Lấy thế nào | Cho ra gì |
| --- | --- | --- |
| MovieLens 32M (GroupLens) | Tải nguyên file zip, **không crawl** | `ratings.csv` (32 triệu rating, có timestamp), `movies.csv` (tên + năm, thể loại), `tags.csv`, `links.csv` (mã IMDb / TMDB) |
| TMDB | Gọi API bằng khoá, theo mã TMDB trong `links.csv` (`scripts/enrich_tmdb.py`): mô tả lấy tiếng Việt (`vi-VN`), không có thì lấy tiếng Anh. **Đã chạy**, lưu vào bảng `movies` của CSDL app (`backend/cinerec.db`, không commit). Bản xuất dùng chung: `data/tmdb/movies_tmdb.csv` (`scripts/export_tmdb.py`), nạp vào máy khác bằng `scripts/migrate_tmdb.py`. Ảnh **không tải về máy**: CSDL chỉ lưu `poster_path`, web tải ảnh thẳng từ `image.tmdb.org` | Mô tả, poster, backdrop, trailer, thời lượng, đạo diễn, diễn viên. Phủ: 27,6 nghìn / 87,6 nghìn phim của kho; 9.546 / 9.693 phim trong từ điển mô hình; 1.985 / 2.000 phim phổ biến nhất |
| Người dùng của app | Qua giao diện web (xem mục 2) | Rating, tag, các danh sách, sự kiện hành vi |
| Quản trị viên | Trang `/admin` | Phim mới (`source = "app"`, movieId từ 10.000.001) |

**2. Cơ chế thu thập từ người dùng**

- **Tường minh**, mỗi thao tác gọi một API và ghi ngay vào CSDL:
  - chấm sao: `POST /ratings`;
  - gắn tag: `POST /movies/{id}/tags`;
  - xem sau / đã xem / không quan tâm: `PUT /me/{list}/{id}`;
  - chọn thể loại ở onboarding: lưu vào `user_genres`.
- **Tiềm ẩn**, qua [events.ts](../web/src/lib/events.ts):
  - web gom sự kiện trong bộ nhớ, cứ 5 giây gửi một lô lên `POST /events`; khi người dùng rời trang thì gửi bằng `sendBeacon`;
  - mỗi sự kiện có `event_id` riêng nên server bỏ qua bản gửi trùng;
  - các loại sự kiện: `impression` (phim hiện ra ở hàng nào, vị trí nào, do phiên bản mô hình nào), `detail_view`, `trailer_play`, `search`.
- **Lỗ hổng cần kiểm:** loại `watch` được khai báo và được tính là tương tác dương, nhưng web không gửi ở đâu cả.

**3. Các bước xử lý.** Dữ liệu đi theo hai luồng, cần phân biệt.

- **Luồng thí nghiệm** (`ml/data.py`, chạy deterministic):
  1. giữ rating ≥ 4;
  2. cắt từ năm 2020;
  3. k-core: mỗi phim ≥ 10 tương tác, mỗi người dùng ≥ 5;
  4. chia theo mốc thời gian 90/5/5;
  5. từ điển phim = các phim có trong train;
  6. sắp chuỗi của từng người dùng theo thời gian;
  7. tạo đặc trưng 326 chiều (TF-IDF chỉ dùng tag trước mốc val để không rò rỉ).
- **Luồng app:**
  - `load_movielens` nạp dữ liệu vào CSDL;
  - `stats.py` tính `rating_avg`, `rating_count`, `recent_count`;
  - khi gợi ý, `service.build_context` ghép lịch sử người dùng (rating đè lên đã xem / xem sau), rồi `seqrec._sequence` lọc ra chuỗi dương;
  - khi fine-tune, `export_positives` xuất tương tác dương ra CSV;
  - `export_training` xuất toàn bộ dữ liệu theo đúng định dạng MovieLens.

**4. Trường nào dùng làm gì.** Đây là bảng khởi đầu, Người 1 phải tự kiểm lại từng dòng trong code.

| Trường | Dùng cho mô hình | Dùng cho app | Hiện chưa dùng |
| --- | --- | --- | --- |
| `ratings.rating` | ≥ 4 thành phần tử của chuỗi dương | Điểm trung bình hiển thị, xếp "Thịnh hành" | Rating < 4: bị bỏ, không làm tín hiệu âm |
| `ratings.timestamp` | Thứ tự chuỗi, chia train/val/test, mốc lọc tag, xếp hạng lại 30 ngày (offline) | `recent_count`, thứ tự lịch sử | Khoảng cách thời gian bên trong mô hình |
| `movies.genres` | 19 chiều multi-hot của đặc trưng nội dung; độ đo đa dạng | Hàng theo thể loại, cold-start theo thể loại, bắt buộc khi thêm phim mới | |
| `movies.year` (tách từ tên phim) | 7 chiều thập niên | Lọc, hiển thị | |
| `tags.tag` | TF-IDF 300 tag phổ biến nhất | Hiển thị | Tag người dùng app gắn: chưa vào đặc trưng phim mới |
| `links` (imdb / tmdb) | | Tra TMDB | |
| `overview`, `cast`, `directors`, `trailer_key`, poster | **không** | Hiển thị | Vector mô tả (PRD có dự kiến) |
| `watched`, `watchlist` | Dương khi chưa có rating (khi gợi ý và khi fine-tune) | Loại phim đã xem khỏi gợi ý; các danh sách | |
| `not_interested` | | Loại khỏi gợi ý | Chưa dùng làm tín hiệu âm |
| `user_genres` | | Cold-start (< 5 tương tác), hàng thể loại | |
| `events.impression` / `detail_view` | | CTR theo hàng trên trang Lab | Chưa dùng huấn luyện |
| `events.trailer_play` / `search` | | | Chỉ lưu và xuất |
| `model_versions` | | Lịch sử phiên bản, cổng đánh giá, rollback | |

#### Phải làm

| Việc | Đầu ra | Xong khi |
| --- | --- | --- |
| D1. Sơ đồ luồng dữ liệu cho cả hai luồng (thí nghiệm, app), có số liệu từng bước lấy từ `meta.json` | 1 hình | Giải thích được mọi con số ở mục 1 của báo cáo |
| D2. Hoàn thiện bảng "trường dùng làm gì" ở trên, kèm dòng code cho từng ô | Bảng | Không còn ô nào đoán |
| D3. Kiểm lại dữ liệu TMDB đã lấy: độ phủ theo độ phổ biến, tỉ lệ mô tả tiếng Việt / tiếng Anh, phim thiếu mô tả. Lưu ý: bộ dữ liệu đóng băng của thí nghiệm (`data/processed`) **chưa có** mô tả; mô tả chỉ nằm trong CSDL app | Bảng độ phủ | Trả lời được câu 1; biết mô tả có dùng được cho mô hình không |
| D4. Thống kê rating: phân bố số sao, % bị bỏ khi cắt ≥ 4, số tương tác theo năm | Biểu đồ + bảng | Trả lời được câu 4 bằng số |
| D5. Thiết kế tập test và OOD (câu 8): vẽ trục thời gian train / val / test, mô tả lát cắt 2017–2019; đề xuất và nếu kịp thì dựng thêm tập phim mới / người dùng mới | 1 trang + hình | Phân biệt được "chia theo thời gian" với "OOD thật" |
| D6. Cùng Người 3 chốt định nghĩa "đã thích" (câu 12) và sửa lỗ hổng sự kiện `watch` (gửi khi xem trailer đủ lâu, hoặc bỏ khỏi danh sách dương) | Bảng quy tắc + sửa code | Huấn luyện, fine-tune và app dùng cùng một quy tắc |
| D7. Nếu Người 2 chọn cải tiến dùng dữ liệu mới (vector mô tả TMDB, khoảng thời gian, tín hiệu âm từ "không quan tâm"), chuẩn bị dữ liệu đó | Mảng `.npy` cùng định dạng `features.npy` | Người 2 nạp được, không phải sửa pipeline |

---

### Người 2: Mô hình

**Mục tiêu:** hiểu được mô hình đề xuất cải tiến cái gì so với nền, thuật toán chạy qua những bước nào, và vì sao cải tiến đó tốt hơn. Nếu đề xuất sửa mô hình thì phải có cùng mức căn cứ như vậy.
**Câu hỏi phụ trách:** 2 (phần mô hình), 3, 5, 6, 7, 9; góp ý a, b, d.
**Đọc:** [ml/models.py](../backend/ml/models.py) (`SeqRec`, `item_repr`, `seq_loss`), [ml/train.py](../backend/ml/train.py) (`MODEL_SPECS`, khởi tạo ấm dòng ~290, `evaluate`, `reranked`), [ml/finetune.py](../backend/ml/finetune.py), [app/recsys/seqrec.py](../backend/app/recsys/seqrec.py), báo cáo mục 3–6, bài SASRec và gSASRec.

#### Phải hiểu được

**1. Cải tiến cái gì.** Nền là SASRec, rồi gSASRec. Đề xuất v2 thêm đúng hai thứ:
- (i) nhánh nội dung ghép với embedding ID bằng cổng;
- (ii) khởi tạo ấm từ gSASRec.

Học tương phản có trong thiết kế nhưng tune tắt đi (λ = 0). Bước xếp hạng lại theo độ phổ biến gần đây là bước hậu xử lý, không thuộc mô hình. **Hiện app chưa bật bước này.**

**2. Các bước thuật toán, từ input đến output** (theo ví dụ ở mục 2):

1. **Input:** chuỗi tối đa 100 movieId người dùng đã thích, cũ → mới, đệm số 0 bên trái.
2. **Biểu diễn từng phim:**
   - e = embedding ID (64 chiều);
   - c = `proj`(vector nội dung 326 chiều) (64 chiều);
   - g = sigmoid(W·[e; c] + b);
   - r = g ⊙ e + (1 − g) ⊙ c.
3. **Cộng embedding vị trí** (thứ tự trong chuỗi, không phải thời gian thật).
4. **Hai block Transformer causal:** mỗi vị trí chỉ nhìn các phim trước nó. Trạng thái ẩn ở vị trí cuối là "vector người dùng" u.
5. **Chấm điểm:** điểm của phim j = u · r_j, tính cho cả 9.693 phim. Bỏ các phim đã thích, lấy top-10.
6. **Huấn luyện (gBCE):**
   - tại mỗi vị trí, phim kế tiếp thật là mẫu dương, 26 phim ngẫu nhiên riêng cho vị trí đó là mẫu âm;
   - hệ số β (tham số t = 0,18) làm nhẹ việc mô hình quá tự tin do lấy mẫu âm;
   - dừng sớm theo NDCG@10 trên validation.
7. **Khởi tạo ấm:**
   - chép trọng số gSASRec đã huấn luyện, đặt bias cổng = 8;
   - lúc đầu g ≈ 1, nên v2 trùng gSASRec; sau đó học tiếp toàn bộ.
8. **Phục vụ trong app:**
   - cùng các bước 1–5, chạy trên CPU;
   - phim mới chưa có embedding ID thì dùng r = (1 − g)·c;
   - người dùng không có embedding riêng, nên người dùng mới được cá nhân hoá ngay khi có phim dương.

**3. Vì sao cải tiến này tốt hơn.** Xem mục 5, bảng bằng chứng. Phải nói được ba ý:
- **gBCE tốt hơn sampled softmax và BCE** trên dữ liệu này: có số liệu, và có giải thích vì sao mẫu âm dùng chung hỏng với loss sigmoid.
- **Nội dung bổ trợ chứ không xung đột:**
  - phim nhiều tương tác đã có embedding ID tốt; phim ít tương tác hoặc phim mới thì ID gần như rỗng, nội dung lấp vào;
  - bằng chứng: độ phủ 0,172 → 0,272; NDCG@10 với phim độ phổ biến trung bình 0,0035 → 0,0153.
- **Giới hạn phải thừa nhận:**
  - về độ chính xác tổng thể, v2 chỉ ngang gSASRec;
  - g trung bình 0,93, tức mô hình vẫn chủ yếu dựa vào ID.

#### Phải làm

| Việc | Đầu ra | Xong khi |
| --- | --- | --- |
| M1. Đưa script ví dụ input / output vào repo (`ml/example.py`), in thêm **một ca trượt** | Script + 3 ví dụ | Mục 2 tái lập được bằng một lệnh |
| M2. Viết các bước thuật toán ở trên thành 1 sơ đồ + 1 trang, mỗi bước kèm số chiều tensor | Sơ đồ + trang | Vẽ lại được trên bảng không cần nhìn |
| M3. Mỗi độ đo một ví dụ tính tay (câu 7) | 1 trang | Tính được NDCG@10 của một người dùng ngay trên bảng |
| M4. Phân tích cổng (câu 5, 6): phân bố g theo nhóm phim head / mid / tail và với phim mới | Biểu đồ + kết luận | Có bằng chứng "bổ trợ" hoặc thừa nhận không có |
| M5. Bảng train / frozen (mục 4). Tuỳ chọn: thí nghiệm đóng băng backbone + embedding ID, chỉ học `proj` + `gate` | Bảng (+ 1 dòng kết quả) | Trả lời câu 9 không ấp úng |
| M6. Slide lý giải kiến trúc (mục 5): sơ đồ v1 cạnh v2 (`docs/figures/compare_gsasrec_v2`) + bảng bằng chứng | Slide | Ai hỏi "sao không giữ CL" cũng trả lời được bằng số |
| M7. **Đề xuất sửa mô hình (nếu làm).** Chọn 1–2 hướng có căn cứ, ví dụ: (1) bật xếp hạng lại trong app với w nhỏ, hoặc chỉ cho người dùng lịch sử ngắn (đã có số offline: 0,0448 → 0,0554); (2) khoảng thời gian giữa các phim, kiểu TiSASRec (trả lời luôn câu 2); (3) vector mô tả TMDB vào nhánh nội dung: mô tả đã có cho 98% phim trong từ điển, nhưng lẫn tiếng Việt và tiếng Anh nên cần mô hình câu đa ngôn ngữ (cần D3, D7); (4) sampled softmax có hiệu chỉnh logQ. Mỗi hướng: giả thuyết vì sao tốt hơn → thí nghiệm cùng giao thức, cùng ngân sách → chọn theo validation → kiểm trên lát cắt 2017–2019 | Thêm dòng vào báo cáo; checkpoint mới nếu thắng | Kết quả được báo cáo trung thực, kể cả khi thua |
| M8. Xuất số liệu cho Người 3 vẽ: NDCG theo độ dài lịch sử, theo độ phổ biến phim, toạ độ 2D của embedding phim (t-SNE / UMAP), top-10 của gSASRec và v2 cho vài người dùng | JSON trong `artifacts/experiments/` | Người 3 vẽ được, không phải chạy mô hình |

---

### Người 3: UI

**Mục tiêu:** tự đề xuất người dùng cần gì khi xem phim và phát triển thêm tính năng; đề xuất admin cần gì để phục vụ mô hình được huấn luyện lại định kỳ; giảm cảm giác "AI slop" của giao diện.
**Câu hỏi phụ trách:** 10, 11, 12 (phần app); góp ý c.
**Đọc:** [web/src/app/page.tsx](../web/src/app/page.tsx), [app/recsys/service.py](../backend/app/recsys/service.py) `home()`, [web/src/app/movies/[id]/movie-view.tsx](../web/src/app/movies/[id]/movie-view.tsx), [web/src/app/lab/page.tsx](../web/src/app/lab/page.tsx), [app/routers/lab.py](../backend/app/routers/lab.py), [web/src/app/admin/page.tsx](../web/src/app/admin/page.tsx), [web/src/app/globals.css](../web/src/app/globals.css), [docs/UI_design.html](UI_design.html).

#### Phải hiểu được

- **Một danh sách gợi ý được tạo ra thế nào:**
  - `service.home()` ghép các hàng: Dành cho bạn, Vì bạn đã xem X, Thịnh hành, theo thể loại, Mới thêm;
  - cold-start (< 5 tương tác) thì chuyển sang thịnh hành theo thể loại;
  - mỗi danh sách gắn `request_id` + `model_version`, và mỗi lần phim hiện ra web gửi một `impression`. Nhờ vậy trang Lab tính được CTR theo hàng.
- **Thao tác nào của người dùng đổi gợi ý ngay:** chấm sao, đã xem, xem sau, không quan tâm. Các thao tác này huỷ cache gợi ý của người dùng.
- **Ba mức cập nhật mô hình và việc trang Lab đang làm được:**
  - Lab hiện có: nút "Làm mới thống kê" và "Fine-tune ngay", cổng đánh giá (NDCG@10 không giảm quá 5%), bảng phiên bản, rollback, CTR theo hàng;
  - Lab chưa có: **lịch tự động**.

#### Phải làm

| Việc | Đầu ra | Xong khi |
| --- | --- | --- |
| U1. **Use case người dùng (tự đề xuất).** Phỏng vấn nhanh 5–10 người xem phim thật (bạn bè), hỏi họ chọn phim thế nào, rồi viết 5–8 use case dạng "Khi …, tôi muốn …, để …". Gợi ý để bắt đầu (không phải đáp án): tối nay xem gì trong 90 phút; xem cùng người khác; biết vì sao được gợi ý và sửa được gợi ý sai; theo dõi phim đã xem / muốn xem; tìm phim giống phim vừa xem. Ưu tiên theo giá trị / công sức, chọn 2–3 cái để làm | 1 trang use case + ưu tiên | Mỗi use case có một màn hình hoặc tính năng cụ thể đi kèm |
| U2. **Trang chủ 2 phần** (góp ý c): **"Vì bạn đã xem"**: mỗi phim gần nhất được chấm ≥ 4 / đánh dấu đã xem ra một hàng phim tương tự. **"Thể loại bạn thích"**: mỗi thể loại đã chọn ra một hàng xếp theo điểm mô hình (hiện code chỉ lấy 2 thể loại, `sorted(ctx.genres)[:2]`). Người dùng mới: ẩn phần 1, phần 2 dùng thịnh hành trong thể loại. Chốt với nhóm: giữ hay bỏ hero, Thịnh hành, Mới thêm | Sửa `service.py` + `page.tsx` + test | pytest + `npm run build` qua |
| U3. **Phát triển 2–3 tính năng từ U1.** Mỗi tính năng phải gửi sự kiện để đo được, và báo Người 1 nếu tạo dữ liệu mới | Code + sự kiện | Đo được CTR / số lần dùng trên Lab |
| U4. **Admin phục vụ mô hình huấn luyện lại định kỳ.** Tự đề xuất rồi làm phần cốt lõi. Gợi ý: lịch fine-tune tự động (mỗi đêm, hoặc khi có ≥ N tương tác dương mới) và hiển thị lần chạy kế tiếp; lịch sử NDCG@10 trên tập cổng theo từng phiên bản (biểu đồ đường); cảnh báo khi cổng `fail` hoặc CTR tụt sau khi đổi phiên bản; số dữ liệu mới từ lần huấn luyện trước; nút chạy huấn luyện lại toàn bộ (mức 3) kèm hướng dẫn GPU; xem trước gợi ý của phiên bản mới cho một người dùng trước khi đưa lên | Trang đề xuất + code lịch tự động + biểu đồ lịch sử | Trả lời được câu 11 bằng một con số, và admin không phải bấm tay |
| U5. **Biểu đồ so sánh mô hình** (câu 10), từ số liệu M8: cột NDCG@10 có thanh sai số; NDCG theo độ dài lịch sử; độ phủ so với độ chính xác (mỗi mô hình một điểm); bản đồ embedding phim tô màu thể loại; top-10 của gSASRec và v2 cho cùng một người dùng | 3–5 biểu đồ trên Lab | Thấy v2 khác gSASRec ở đâu mà không cần đọc bảng |
| U6. **Giảm AI slop.** Rà toàn bộ giao diện, liệt kê và sửa. Ứng viên quan sát được trong code (tự đánh giá có nên sửa không): gradient trang trí ở avatar, hero và nền trailer; emoji ℹ️ trong banner; chip / pill bo tròn khắp nơi; khung `.why` viền trái màu nhấn; dòng "Danh sách sinh bởi v1.1.0" hiện cho người dùng thường; câu chữ chung chung kiểu "Chọn riêng theo sở thích của bạn"; trang Quản trị giải thích cơ chế mô hình cho người dùng; mọi hàng cùng một kiểu thẻ poster. Nguyên tắc: mỗi chi tiết phải phục vụ một use case ở U1; dùng poster / backdrop thật (đã có cho phần lớn phim) thay cho trang trí; câu chữ cụ thể theo phim | Danh sách trước / sau + ảnh chụp | Một người ngoài nhóm không chỉ ra được chỗ nào "trông như AI làm" |
| U7. Cùng Người 1 làm D6: nút "Đã xem" nhắc chấm sao; gửi sự kiện `watch` khi xem trailer đủ lâu | | |

---

## 7. Phụ thuộc và thứ tự

```
Làm song song ngay:  D1, D2, D4 · M1, M2, M3 · U1, U2, U6
D3 (kiểm dữ liệu TMDB) ──► D7 ──► M7 hướng (3)
D6 (định nghĩa "đã thích") ──► U3, U7
M8 (số liệu)    ──► U5
U1 (use case)   ──► U3, U4
M4, M5          ──► M6
M7 (sửa mô hình, nếu làm) chỉ bắt đầu sau M2–M6: hiểu chắc mô hình hiện tại trước rồi mới sửa
Cuối cùng: mỗi người trình bày phần của mình cho 2 người kia nghe, người nghe hỏi vặn bằng 12 câu ở mục 3
```

**Chạy được trên máy:** checkpoint `backend/artifacts/proposed-v2` và dữ liệu `data/processed/ml32m_2020` đã có sẵn ở máy của Đức Anh (không commit lên git). Người cần thì xin bản nén, hoặc tự dựng lại bằng lệnh trong README.

**Cả nhóm phải chốt:**
- định nghĩa "đã thích" (câu 12, D6);
- bố cục trang chủ (U2);
- quy tắc tần suất cập nhật (U4);
- có sửa mô hình hay không, và theo hướng nào (M7).
