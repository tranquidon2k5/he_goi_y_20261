# Phân tích UI trang chủ Netflix — vì sao họ thiết kế như vậy, và CineRec học được gì

Người làm: UI (Người 3) · Ngày: 06/12/2026 · Liên quan [phan_cong.md](phan_cong.md): U1, U2, U3, U6

**Cách làm.**
- Mở `netflix.com/browse` bằng Playwright, đã đăng nhập, cửa sổ 1440 × 900.
- Đo kích thước và style thật bằng `getComputedStyle` / `getBoundingClientRect`.
- Hover thử thẻ phim và cuộn trang để xem trạng thái thay đổi.
- Ảnh chụp chỉ để tham khảo, lưu ở `.playwright-mcp/` (đã gitignore, không commit).

**Nguyên tắc đọc tài liệu này.** Mỗi chi tiết đi theo 3 bước: **thấy gì** → **để làm gì** → **CineRec áp dụng ra sao**. Chỉ bắt chước *lý do*, không chép thương hiệu (logo, màu đỏ, font Netflix Sans, badge "TOP 10" nguyên mẫu).

---

## 0. Mục tiêu gốc: rút ngắn thời gian chọn được phim

Toàn bộ trang chủ Netflix xoay quanh một con số, do chính Netflix công bố (Gomez-Uribe & Hunt, 2015):
- Một người dùng thường **mất hứng sau khoảng 60–90 giây** chọn phim.
- Trong thời gian đó họ lướt **10–20 phim** và xem kỹ **khoảng 3 phim**, trên 1–2 màn hình.
- Không chọn được thì họ tắt app. Đó là một lần "thất bại" của hệ gợi ý.

Cùng bài báo cho biết khoảng **80% giờ xem đến từ gợi ý**, không phải từ tìm kiếm.

Vì vậy mọi quyết định bên dưới đều trả lời một câu hỏi: **chi tiết này giúp người dùng quyết định nhanh hơn, hay làm họ chậm lại?** CineRec nên dùng đúng câu hỏi này để rà UI (U6).

---

## 1. Số đo thực tế

| Thành phần | Số đo (1440 px) |
| --- | --- |
| Nền trang | `#141414` (xám rất đậm, không phải đen tuyệt đối) |
| Header | cao 80 px; khi cuộn chuyển sang nền đen đặc `#000` |
| Mục nav đang chọn | nền xám mờ, bo tròn kiểu viên thuốc |
| Billboard (phim nổi bật) | khung 1329 × 610, **bo 24 px**, đổ bóng `10px 20px 32px rgba(0,0,0,.45)`, lề trái 48 px |
| Nền phía sau billboard | gradient SVG lấy màu chủ đạo từ ảnh của phim (ánh màu loang ra quanh khung) |
| Mô tả trên billboard | chữ 20 px, rộng khoảng 520 px, 3 dòng |
| Nút Play | nền trắng, chữ đen, 18 px / 500, cao 48 px, bo tròn hết cỡ |
| Nút More Info | nền `rgba(128,128,128,.4)` (xám trong suốt), chữ trắng |
| Tiêu đề hàng | 24 px / 500, chữ trắng, **không có phụ đề** |
| Thẻ phim | **ngang 16:9, 259 × 146**, bo 12 px; 5 thẻ + một phần thẻ thứ 6 lộ ra ở mép phải |
| Thẻ khi hover | phóng to khoảng 1,5 lần, nổi lên trên các thẻ khác, hiện thanh nút ▶ ＋ 👍 ⌄ và dòng thông tin |
| Khoảng cách giữa các hàng | khoảng 227 px tính từ tiêu đề hàng này tới tiêu đề hàng sau |

Thứ tự hàng quan sát được trên một tài khoản:
1. Gen Z Rewatch Favorites
2. **Continue Watching for Guest**
3. **Today's Top Picks for You**
4. Critically Acclaimed TV Shows
5. US TV Dramas
6. Anime
7. Survival TV shows

---

## 2. Từng thành phần: thấy gì → để làm gì → áp dụng

### 2.1 Billboard: một phim, chiếm gần hết màn hình đầu tiên

**Thấy gì.**
- Chỉ **một** phim, ảnh tràn khung.
- Tên phim viết bằng logo chữ lớn; một dòng meta: `Show • Romance • 2026 • Limited Series • T13`.
- Mô tả 3 dòng; đúng **2 nút**.
- Góc phải dưới có một nhãn nhỏ: "Starring Kim Seon-ho and Go Youn-jung".

**Để làm gì.**
- *Giảm lựa chọn ở màn hình đầu.* Ngay khi vào trang, người dùng thấy một câu trả lời sẵn cho câu hỏi "xem gì bây giờ?". Nếu hợp, họ bấm Play luôn, không cần lướt.
- *Chỉ 2 nút, một nút nổi bật.* Nút trắng (Play) là hành động chính, nút xám (More Info) là hành động phụ. Không có nút thứ 3 để phân vân.
- *Mô tả viết như lời rủ rê* ("swoon-worthy comedy…"), không viết như tóm tắt bách khoa. Mục đích là tạo cảm xúc, không phải cung cấp đủ thông tin.
- *Nhãn "Starring…" là một lý do để tin.* Nó trả lời "vì sao phim này đáng xem" bằng một chi tiết cụ thể.
- *Bo góc và đổ bóng* tách billboard khỏi các hàng phía dưới, để người dùng hiểu đây là "một đề xuất", không phải "một hàng".

**CineRec áp dụng.**
- Giữ hero, nhưng chỉ còn **2 nút**: "Xem trailer" (nổi bật) và "Chi tiết". Chuyển "Xem sau" và "Không quan tâm" vào trang chi tiết hoặc thẻ hover.
- Nhãn lý do ở góc phải dưới dùng dữ liệu thật của mô hình (`hero.reason`), ví dụ: *"Vì bạn chấm Inception 5★ · cùng Khoa học viễn tưởng"*. Nhãn ngắn, cụ thể này thay cho khung `.why` viền trái hiện tại (U6).
- Mô tả: dùng `overview` từ TMDB, giới hạn 3 dòng.
- **Điều kiện:** billboard chỉ thuyết phục khi có ảnh thật. Xem mục 4.

### 2.2 Hàng (row): bố cục hai chiều

**Thấy gì.**
- Trang gồm nhiều hàng chồng lên nhau, mỗi hàng là một chủ đề.
- Trong mỗi hàng, phim xếp từ trái sang phải.

**Để làm gì.**
- *Hai trục mang hai ý nghĩa.* Trục dọc là **chủ đề / lý do** (hàng nào), trục ngang là **thứ hạng trong chủ đề** (phim nào đứng trước). Người dùng lướt dọc để chọn tâm trạng, rồi lướt ngang trong tâm trạng đó.
- *Mắt người đọc theo hình chữ F.* Góc trên bên trái được nhìn nhiều nhất, nên phim tốt nhất của hàng tốt nhất được đặt ở đó.
- *Thứ tự hàng cũng được cá nhân hoá.* Netflix có bài "Learning a Personalized Homepage" (2015) mô tả việc chọn và sắp xếp hàng cho từng người. Hai tài khoản khác nhau sẽ thấy thứ tự hàng khác nhau.
- *Nhiều hàng = nhiều lý do khác nhau.* Mỗi hàng là một giả thuyết về sở thích: lịch sử xem, độ phổ biến, thể loại, giai đoạn trong ngày. Nếu một giả thuyết sai, hàng tiếp theo vẫn có thể trúng.

**CineRec áp dụng (U2, góp ý c).**
- Bố cục 2 phần mà nhóm cần làm khớp với cách nghĩ này:
  - **Phần 1 "Vì bạn đã xem X"**: mỗi phim neo ra một hàng;
  - **Phần 2 "Thể loại bạn thích"**: mỗi thể loại ra một hàng, xếp theo điểm mô hình.
- Trong mỗi hàng, giữ thứ tự theo điểm mô hình. Phim có điểm cao nhất đứng đầu bên trái.
- Câu hỏi cần chốt: thứ tự giữa các hàng là cố định, hay sắp theo điểm trung bình của mô hình trên từng hàng? Sắp theo điểm thì giống Netflix hơn và tận dụng được mô hình.

### 2.3 Tiêu đề hàng: ngắn, nói thẳng lý do, không có phụ đề

**Thấy gì.**
- Ví dụ: "Continue Watching for **Guest**", "Today's Top Picks **for You**", "Survival TV shows".
- Chữ 24 px, không có dòng phụ đề nào.

**Để làm gì.**
- *Tiêu đề chính là lời giải thích của hệ gợi ý.* "Vì bạn đã xem X" vừa là tên hàng, vừa là lý do. Không cần thêm chữ.
- *Có tên người dùng* để người dùng cảm thấy danh sách được làm riêng cho mình.
- *Không có phụ đề chung chung.* Mỗi chữ thêm vào là thêm thời gian đọc.

**CineRec áp dụng (U6).**
- **Bỏ** các phụ đề "Chọn riêng theo sở thích của bạn", "Có thể bạn cũng thích", "Được chấm nhiều nhất gần đây".
- Tiêu đề phải cụ thể: "Vì bạn đã xem *Inception*", "Hài — dành cho Tester", "Đang được chấm nhiều tuần này".
- "Xem tất cả" chỉ hiện khi rê chuột vào tiêu đề hàng.

### 2.4 Thẻ ngang 16:9, và thẻ thứ 6 bị cắt dở

**Thấy gì.**
- Thẻ hình chữ nhật nằm ngang, kích thước 259 × 146.
- Tên phim nằm **trong ảnh** (logo chữ), không có dòng chữ bên dưới thẻ.
- Thẻ thứ 6 chỉ lộ ra một phần ở mép phải.

**Để làm gì.**
- *Ảnh là yếu tố quyết định số 1.* Netflix có bài "Artwork Personalization at Netflix" (2017): ảnh đại diện là thứ ảnh hưởng mạnh nhất tới việc người dùng có bấm vào phim hay không. Họ còn chọn **ảnh khác nhau cho từng người**: người thích hài thấy cảnh hài, người thích lãng mạn thấy cặp đôi.
- *Ảnh ngang hiện được cảnh phim và nhân vật*, nên truyền tải không khí phim tốt hơn poster dọc khi thẻ nhỏ.
- *Thẻ bị cắt là gợi ý "còn nữa, cuộn tiếp đi"*, không cần mũi tên hay chữ hướng dẫn.
- *Bỏ chữ dưới thẻ* để hàng gọn, mắt chỉ phải quét ảnh.

**CineRec áp dụng.**
- Chuyển hàng trang chủ sang thẻ ngang, nhưng **chỉ khi có `backdrop_url` thật**. Không có ảnh thì thẻ dọc hiện tại (có in tên phim) vẫn dễ đọc hơn.
- Để một phần thẻ cuối lộ ra ở mép phải.
- Câu hỏi 10 trong `phan_cong.md` nói về việc chứng minh mô hình. Ý "mỗi người thấy ảnh khác nhau" có thể nêu như hướng mở rộng, không cần làm.

### 2.5 Nhãn trên thẻ: chỉ khi có tin mới

**Thấy gì.**
- Các nhãn: "TOP 10" ở góc trên trái, "New Episode", "Recently Added", "Watch Now".
- Phần lớn thẻ **không có nhãn nào**.

**Để làm gì.**
- *Nhãn là tín hiệu khẩn cấp hoặc tín hiệu xã hội.* "Mới có", "đang hot", "nhiều người xem" tạo lý do để bấm **ngay bây giờ**.
- *Ít nhãn thì nhãn mới có giá trị.* Nếu thẻ nào cũng có nhãn, mắt sẽ bỏ qua tất cả.

**CineRec áp dụng.**
- Chỉ dùng 2 nhãn:
  - "Mới thêm" cho phim có `is_new`;
  - thứ hạng nhỏ ("#1 tuần này") cho hàng thịnh hành.
- Tự thiết kế kiểu nhãn riêng, không dùng ô đỏ "TOP 10" của Netflix.
- Bỏ điểm ★ trên mọi thẻ ở trang chủ. Netflix không hiện điểm số ở lưới; điểm số khiến người dùng so sánh thay vì cảm nhận. Điểm chuyển vào thẻ hover và trang chi tiết.

### 2.6 Thẻ phóng to khi hover: xem trước mà không phải rời trang

**Thấy gì.**
- Rê chuột khoảng nửa giây thì thẻ phóng to khoảng 1,5 lần và nổi lên trên các thẻ khác.
- Thẻ hiện hàng nút ▶ ＋ 👍 ⌄ và dòng thông tin (độ tuổi, số mùa, HD).

**Để làm gì.**
- *Biến "xem kỹ khoảng 3 phim" thành rẻ.* Người dùng đánh giá một phim mà không mất ngữ cảnh trang, không phải tải trang mới rồi bấm quay lại.
- *Có độ trễ* để lướt nhanh qua không bị bật lên liên tục.
- *Nút 👍 và ＋ là phản hồi một chạm.* Mỗi lần bấm là thêm một tín hiệu cho hệ gợi ý, mà gần như không tốn công của người dùng.

**CineRec áp dụng (U3, U7).**
- Thẻ hover gồm:
  - nút ▶ trailer, ＋ Xem sau, ✕ Không quan tâm;
  - năm, thời lượng, ★ điểm, thể loại;
  - một dòng lý do "Vì bạn đã xem X".
- Mỗi nút gửi sự kiện (`watchlist_add`, `not_interested`…) để Lab đo được. Đây chính là yêu cầu "mỗi tính năng phải gửi sự kiện" ở U3.
- Trên điện thoại không có hover, nên chạm vào thẻ sẽ mở trang chi tiết.

### 2.7 "Continue Watching" đứng hàng thứ 2

**Thấy gì.**
- Mỗi thẻ có một thanh tiến độ đỏ / trắng ở dưới.
- Hàng này đứng ngay sau hàng đầu tiên.

**Để làm gì.**
- *Việc dễ nhất là xem tiếp phim đang dở.* Người dùng không phải quyết định gì cả.

**CineRec áp dụng.**
- CineRec không phát phim, nên tương đương gần nhất là hàng **"Danh sách xem sau"** (watchlist), đặt ở hàng 2. Đây là danh sách người dùng đã tự chọn, nên tỷ lệ bấm thường cao. Đề xuất này thuộc U1/U3, cần chốt với nhóm.

### 2.8 Màu và chữ: tối, trung tính, để ảnh nổi lên

**Thấy gì.**
- Nền `#141414` (không phải đen tuyệt đối), chữ trắng.
- Màu nhấn duy nhất là đỏ thương hiệu, dùng rất ít.
- Nút chính màu **trắng**, không phải màu thương hiệu.
- Không có gradient trang trí; gradient duy nhất là ánh màu lấy từ ảnh phim.

**Để làm gì.**
- *Giao diện lùi lại phía sau, để ảnh phim là thứ duy nhất có màu.* Như phòng chiếu tắt đèn.
- *Màu chỉ đến từ nội dung.* Ánh nền phía sau billboard lấy từ ảnh, nên mỗi phim cho trang một bầu không khí riêng.

**CineRec áp dụng (U6: giảm "AI slop").**
- Bỏ các gradient trang trí: avatar cam–đỏ, nền hero, khung `.why`, cột biểu đồ.
- Nền chuyển sang xám trung tính, màu vàng `--accent` chỉ dùng cho trạng thái "đang chọn".
- Nút chính có thể là nền trắng, chữ đen.

### 2.9 Những thứ Netflix **không** hiện

- Không hiện phiên bản mô hình, điểm số mô hình, hay giải thích kỹ thuật.
- Không có banner thông báo hệ thống trên trang chủ.

→ Với CineRec (U6):
- Dòng "Danh sách sinh bởi v1.1.0" chỉ hiện cho admin.
- Banner cold-start bỏ emoji ℹ️, viết thành một câu ngắn có nút: *"Chấm thêm 3 phim để gợi ý riêng cho bạn → Chấm ngay"*.

---

## 3. Những điều **không** nên bắt chước

- **Thương hiệu:** logo, màu đỏ, font Netflix Sans, badge "TOP 10" nguyên mẫu. CineRec giữ tên, logo và màu riêng.
- **Mẫu thiết kế giữ chân quá mức:** trailer tự phát có tiếng, tự chuyển tập tiếp theo. Đồ án là hệ gợi ý, không phải app tối đa thời gian xem.
- **Bố cục phụ thuộc vào ảnh khi chưa có ảnh.** Đây là rủi ro lớn nhất (mục 4).

## 4. Điều kiện tiên quyết: chưa có ảnh

Trong CSDL local hiện có **0 / 9.742 phim có `poster_path` hoặc `backdrop_path`**, và chưa phim nào có mô tả hay trailer. Nguyên nhân là chưa chạy `scripts/enrich_tmdb.py` (chưa có khoá TMDB, việc D3).

Hệ quả: mọi lý do ở 2.1, 2.4, 2.6 đều dựa trên **ảnh**. Nếu làm bố cục giống Netflix mà chỉ có ô gradient, trang sẽ trông còn "AI" hơn hiện tại.

→ **Thứ tự hợp lý:**
1. D3: lấy khoá TMDB và chạy `enrich_tmdb` cho khoảng 2.000 phim phổ biến nhất.
2. Sau đó mới chuyển sang billboard có ảnh và thẻ ngang.
3. Những việc **không cần ảnh** làm được ngay:
   - tiêu đề hàng cụ thể, bỏ phụ đề;
   - billboard 2 nút + nhãn lý do;
   - thẻ hover có sự kiện;
   - bỏ gradient trang trí;
   - ẩn phiên bản mô hình với người dùng thường;
   - bố cục 2 phần (U2).

## 5. Bố cục trang chủ đề xuất cho CineRec

```
┌──────────────────────────────────────────────────────────────┐
│ CineRec   Trang chủ  Khám phá  Danh sách của tôi      🔍  [T] │  header: nền tối đặc khi cuộn
├──────────────────────────────────────────────────────────────┤
│ ╭──────────────────────────────────────────────────────────╮ │
│ │  TÊN PHIM (lớn)                                          │ │  billboard: 1 phim, điểm cao nhất
│ │  2010 · Khoa học viễn tưởng · 148 phút                    │ │
│ │  Mô tả 3 dòng…                                            │ │
│ │  [▶ Xem trailer]  [Chi tiết]     ┌ Vì bạn chấm Inception 5★┐│ │  nhãn lý do = hero.reason
│ ╰──────────────────────────────────────────────────────────╯ │
│ Danh sách xem sau                                            │  việc dễ nhất (giống Continue Watching)
│ [▭][▭][▭][▭][▭][▭▸                                            │
│ ── Phần 1: Vì bạn đã xem ──                                  │  U2
│ Vì bạn đã xem Inception        [▭][▭][▭][▭][▭][▭▸             │
│ Vì bạn đã xem Interstellar     [▭][▭][▭][▭][▭][▭▸             │
│ ── Phần 2: Thể loại bạn thích ──                             │  U2: mọi thể loại đã chọn
│ Hài                            [▭][▭][▭][▭][▭][▭▸             │
│ Khoa học viễn tưởng            [▭][▭][▭][▭][▭][▭▸             │
│ Đang được chấm nhiều tuần này  [#1][#2][#3]…                 │  (chốt: giữ / bỏ)
│ Mới thêm vào kho               [Mới][Mới]…                   │  (chốt: giữ / bỏ)
└──────────────────────────────────────────────────────────────┘
Người dùng mới (< 5 tương tác): ẩn Phần 1 và hàng Xem sau; Phần 2 dùng thịnh hành trong thể loại.
```

## 6. Cần nhóm chốt trước khi sửa code

1. Giữ hay bỏ: billboard, "Thịnh hành", "Mới thêm" (U2 yêu cầu chốt).
2. Thứ tự hàng: cố định hay sắp theo điểm mô hình?
3. Có thêm hàng "Danh sách xem sau" ở vị trí 2 không? Hàng này cần thêm sự kiện để đo CTR (U3).
4. Ai lấy khoá TMDB (D3), và lấy khi nào? Việc chuyển sang thẻ ngang phụ thuộc vào đó.

## Tài liệu

- C. Gomez-Uribe, N. Hunt. *The Netflix Recommender System: Algorithms, Business Value, and Innovation.* ACM TMIS, 2015. Nguồn của số liệu 60–90 giây, 10–20 phim và 80% giờ xem.
- Netflix Technology Blog. *Learning a Personalized Homepage*, 2015. Nói về chọn và sắp xếp hàng theo từng người.
- Netflix Technology Blog. *Artwork Personalization at Netflix*, 2017. Nói về chọn ảnh đại diện theo từng người.
