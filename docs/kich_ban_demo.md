# Kịch bản demo: cá nhân hoá tức thì và vòng học liên tục

Thời lượng khoảng 8 phút. Kết quả trong ngoặc là số liệu khi chạy thử ngày 10/12/2026 trên bản sao CSDL. Khi demo thật, kết quả có thể lệch nhẹ.

## Chuẩn bị trước buổi demo

1. Tạo dữ liệu demo. Bước này xoá rồi tạo lại toàn bộ tài khoản @demo.cinerec.vn:
   ```
   cd backend
   uv run python -m scripts.seed_demo
   ```
2. Khởi động lại backend để dịch vụ gợi ý nạp lại thống kê phim:
   ```
   uv run uvicorn app.main:app --port 8000
   ```
   Sau đó chạy web bằng `npm run dev` trong thư mục `web`.
3. Mở hai cửa sổ trình duyệt:
   - **Cửa sổ A**, dùng chế độ thường: đăng nhập `ganxong@demo.cinerec.vn`, mật khẩu `demo1234`.
   - **Cửa sổ B**, dùng chế độ ẩn danh: đăng nhập `admin@cinerec.vn`, mở trang Lab.
4. Mở sẵn một terminal ở thư mục `backend` để dùng ở cảnh 5.
5. Kiểm tra trang Lab: bản live là **v1.1.1**, và nút "Quay về" trỏ tới **v1.1.0**.

Bảng tài khoản demo:

| Tài khoản | Trạng thái | Dùng để |
|---|---|---|
| ganxong@demo.cinerec.vn | Đã chọn Animation và Comedy, đã chấm 2 phim: WALL·E, Up | Còn 1 phim nữa là vượt ngưỡng cold-start, hiện là 3 phim |
| trinhdien@demo.cinerec.vn | Tài khoản trống, chưa onboarding | Demo từ bước đăng ký, nếu có thời gian |
| hoathinh01..08, kinhdi01..08, vientuong01..08, langman01..08, hinhsu01..08 | Mỗi người có 15–30 phim chấm cao trong nhóm thể loại của mình | Đóng vai khán giả đã dùng app trong 3 ngày qua, là dữ liệu cho fine-tune |

## Cảnh 1: Người dùng mới, chưa đủ dữ liệu (cửa sổ A, khoảng 1 phút)

- **Thao tác:** mở trang chủ.
- **Kết quả mong đợi:**
  - Chưa có hàng "Dành cho bạn".
  - Có dòng nhắc "Chấm thêm 1 phim bạn đã xem để trang này gợi ý riêng cho bạn".
  - Các hàng hiện ra là "Thịnh hành" lọc theo hai thể loại đã chọn, và các hàng Animation, Comedy.
- **Lời dẫn:** "Dưới 3 phim, hệ thống chưa đủ tín hiệu để cá nhân hoá. Thay vào đó, hệ thống gợi ý phim đang được chấm nhiều trong các thể loại người dùng chọn lúc đăng ký."

## Cảnh 2: Vượt ngưỡng, gợi ý được cá nhân hoá ngay (khoảng 1 phút)

- **Thao tác:** tìm phim **Toy Story**, chấm 5 sao, rồi quay về trang chủ.
- **Kết quả mong đợi:**
  - Hàng "Dành cho bạn" xuất hiện, gồm Ratatouille, Toy Story 2, Inside Out, Toy Story 3, Aladdin…
  - Mỗi phim có lý do đi kèm, ví dụ "Vì bạn đã xem Up".
  - Có thêm hai hàng "Vì bạn đã xem Toy Story" và "Vì bạn đã xem Up". Trong lần chạy thử, 11/12 phim là hoạt hình.
- **Lời dẫn:** "Gợi ý thay đổi ngay sau một lượt chấm, mô hình không phải học lại. Đầu vào của mô hình là chuỗi các phim người dùng thích gần nhất. Chuỗi thay đổi thì kết quả thay đổi."

## Cảnh 3: Đổi gu, gợi ý đổi theo tức thì (khoảng 1,5 phút)

- **Thao tác:** chấm 5 sao cho đủ 5 phim kinh dị: The Shining, Jaws, The Exorcist, The Omen, The Blair Witch Project. Sau đó quay về trang chủ.
  - Nếu chỉ chấm 3 phim, gợi ý sẽ là pha trộn: trong lần chạy thử, 7/12 phim là kinh dị và 4/12 là hoạt hình. Kết quả này cũng dùng được nếu dẫn là "gu pha trộn". Muốn thấy sự chuyển hẳn sang kinh dị thì cần đủ 5 phim.
- **Kết quả mong đợi:**
  - Hàng "Dành cho bạn" chuyển sang Texas Chainsaw Massacre, Rosemary's Baby, Carrie, Evil Dead, Scream… Trong lần chạy thử với 5 phim, 11/12 phim là kinh dị và 0 phim là hoạt hình.
  - Hàng Animation đổi sang các phim hoạt hình hợp gu kinh dị như Nightmare Before Christmas, Coraline.
- **Lời dẫn:** "Đây là cập nhật mức 1. Trọng số mô hình vẫn là của phiên bản v1.1.1, chỉ có chuỗi đầu vào thay đổi. Mô hình tuần tự ưu tiên các tương tác gần nhất, nên sở thích mới thể hiện ngay."

## Cảnh 4: Quản trị thêm phim mới (cửa sổ B, khoảng 1 phút)

- **Thao tác:** vào trang quản trị phim, thêm phim với các thông tin sau, rồi lưu:
  - Tên: Inside Out 2
  - Năm: 2024
  - Thể loại: Animation, Children, Comedy, Drama
  - TMDB id: 1022789, chọn lấy dữ liệu từ TMDB
- **Kết quả mong đợi:** ở cửa sổ A, phim xuất hiện ngay trong hàng "Mới thêm vào kho".
- **Lời dẫn:** "Phim này ra sau thời điểm dữ liệu MovieLens kết thúc, nên mô hình chưa từng thấy nó. Hệ thống tạm biểu diễn phim bằng thể loại và thập niên. Ở lần fine-tune tới, phim sẽ được nối vào từ điển của mô hình."

## Cảnh 5: Khán giả tiếp tục dùng app (terminal, khoảng 20 giây)

- **Thao tác:** chạy lệnh
  ```
  uv run python -m scripts.seed_demo --simulate-new-movies
  ```
  Lệnh này cho một nhóm khán giả demo có gu phù hợp chấm cao phim mới. Lần chạy thử có 7/16 khán giả chấm.
- **Thao tác:** tải lại trang Lab.
- **Kết quả mong đợi:** ô "Tương tác mới chờ học" hiện khoảng 1.180.

## Cảnh 6: Fine-tune và cổng đánh giá (cửa sổ B, khoảng 2,5 phút)

- **Thao tác:** bấm **Fine-tune** ngay đầu cảnh. Quá trình chạy khoảng 2 phút trên CPU, dùng thời gian chờ đó để nói lời dẫn.
- **Lời dẫn trong lúc chờ:**
  - Dữ liệu fine-tune gồm toàn bộ tương tác dương của người dùng app, cộng 3.000 người dùng MovieLens lấy làm replay để mô hình không quên kiến thức cũ.
  - Huấn luyện 2 epoch với learning rate thấp.
  - Sau đó, mô hình cũ và mô hình mới được chấm trên cùng một tập giữ riêng. Mô hình mới chỉ được đưa lên live khi NDCG@10 không giảm quá 5%.
- **Kết quả mong đợi:**
  - Phiên bản **v1.1.2** chuyển sang live.
  - Phần ghi chú: "NDCG@10 cổng 0,0421 → 0,0418, 1 phim mới". Cổng chấm trên 2.681 ca MovieLens và 49 ca người dùng app.
  - Ở cửa sổ A, dòng nhỏ cuối trang chủ hiện phiên bản v1.1.2. Dòng này chỉ hiện với tài khoản admin.
- **Lời dẫn khi có kết quả:** "Lần này mô hình mới không tốt hơn, chỉ giữ nguyên chất lượng trong ngưỡng cho phép. Vai trò của fine-tune là đưa người dùng và phim mới vào trọng số mô hình mà không làm giảm chất lượng. Cá nhân hoá theo hành vi thì đã có ngay ở cảnh 2 và 3. Nếu mô hình mới làm giảm NDCG@10 quá 5%, cổng sẽ chặn, và bản cũ vẫn tiếp tục chạy."

## Cảnh 7: Quay về phiên bản trước (khoảng 30 giây)

- **Thao tác:** bấm **Quay về v1.1.1**.
- **Kết quả mong đợi:** v1.1.1 chuyển lại thành live, dịch vụ gợi ý nạp lại ngay mà không phải khởi động lại.

## Những điểm không nên trình diễn

- **Không mở trang "phim tương tự" của Inside Out 2**, cả trước lẫn sau fine-tune. Kết quả sẽ lạc đề, ví dụ Made in Abyss, Barbie, Anthropocene. Lý do: mô hình v2 dùng cơ chế khởi tạo ấm, gần như tắt nhánh nội dung, nên biểu diễn của phim mới gần bằng không. Bảy lượt chấm qua 2 epoch fine-tune cũng chưa đủ để học được biểu diễn tốt.
- **Không nói rằng fine-tune làm gợi ý tốt hơn.** Số liệu cho thấy chất lượng giữ nguyên trong ngưỡng 5%, không tăng.

## Tập dượt lại từ đầu

1. Ở cửa sổ B, xoá phim Inside Out 2 và quay về v1.1.1 nếu chưa làm.
2. Chạy lại `uv run python -m scripts.seed_demo`. Lệnh này tạo lại tài khoản ganxong với số phim bằng ngưỡng cold-start trừ 1, tức 2 phim với ngưỡng hiện tại.
3. Khởi động lại backend.

Lần fine-tune tiếp theo sẽ có tên v1.1.3. Thư mục của các phiên bản cũ không bị ghi đè.

Để xoá toàn bộ dữ liệu demo, chạy `uv run python -m scripts.seed_demo --reset`. Bản sao lưu CSDL trước khi seed nằm ở `backend/cinerec.before-demo-seed.db`.
