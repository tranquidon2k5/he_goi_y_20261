# Dữ liệu

## 1. Bộ dữ liệu MovieLens 32M

### 1.1. Giới thiệu

MovieLens 32M là bộ dữ liệu đánh giá phim do nhóm nghiên cứu GroupLens thuộc Đại học Minnesota thu thập từ hệ thống gợi ý phim MovieLens và công bố vào tháng 10 năm 2023. Bộ dữ liệu gồm 32.000.204 lượt đánh giá và 2.000.072 tag do 200.948 người dùng tạo ra cho 87.585 bộ phim, trải dài từ tháng 01 năm 1995 đến tháng 10 năm 2023. Mỗi người dùng trong bộ dữ liệu có ít nhất 20 lượt đánh giá, mọi thông tin định danh đều đã được ẩn danh hoá.

Bộ dữ liệu được phân phối dưới dạng bốn tệp văn bản phân tách bằng dấu phẩy, mô tả trong Bảng 1.

**Bảng 1.** Cấu trúc bộ dữ liệu MovieLens 32M

| Tệp | Trường | Nội dung |
|---|---|---|
| ratings.csv | userId, movieId, rating, timestamp | Mỗi dòng là một lượt đánh giá, điểm từ 0,5 đến 5 với bước 0,5, thời điểm tính bằng giây theo giờ UTC |
| tags.csv | userId, movieId, tag, timestamp | Mỗi dòng là một tag dạng văn bản tự do do người dùng gắn cho một phim |
| movies.csv | movieId, title, genres | Tên phim kèm năm phát hành ở cuối tiêu đề, danh sách thể loại phân tách bằng dấu gạch đứng |
| links.csv | movieId, imdbId, tmdbId | Mã định danh tương ứng của phim trên IMDb và TMDB |

### 1.2. Thống kê mô tả

Bảng 2 tóm tắt các chỉ số chính của bộ dữ liệu.

**Bảng 2.** Thống kê tổng quan MovieLens 32M

| Chỉ số | Giá trị |
|---|---|
| Số lượt đánh giá | 32.000.204 |
| Số người dùng | 200.948 |
| Số phim trong danh mục | 87.585 |
| Số phim có ít nhất một lượt đánh giá | 84.432 |
| Mật độ ma trận người dùng – phim | 0,19% |
| Điểm trung bình | 3,54 |
| Số lượt đánh giá mỗi người dùng | trung vị 73, trung bình 159, lớn nhất 33.332 |
| Số lượt đánh giá mỗi phim | trung vị 5, trung bình 379, lớn nhất 102.929 |
| Tỷ lệ lượt đánh giá từ 4 điểm trở lên | 49,8% |
| Số tag | 2.000.072 |

**Phân bố theo thời gian.** Số lượt đánh giá không đều giữa các năm, với các đỉnh vào năm 2000, 2005 và giai đoạn 2015–2017. Giai đoạn 2020–2023 có 4.635.230 lượt đánh giá và giảm dần qua từng năm, như thể hiện ở Hình 1.

![Hình 1](hinh_rating_theo_nam.png)

**Hình 1.** Số lượt đánh giá theo năm, phần tô đậm là giai đoạn được dùng để huấn luyện

**Phân bố điểm.** Điểm đánh giá lệch về phía cao. Mức 4,0 xuất hiện nhiều nhất với 26,1% tổng số lượt, tiếp theo là mức 3,0 với 18,9%. Các mức điểm nguyên được chọn nhiều hơn hẳn các mức nửa điểm liền kề. Những lượt đánh giá từ 4 điểm trở lên chiếm gần một nửa dữ liệu, đây là căn cứ để chọn ngưỡng tương tác dương ở mục 2.1.

![Hình 2](hinh_phan_bo_diem.png)

**Hình 2.** Phân bố điểm đánh giá, phần tô đậm là các mức được coi là tương tác dương

**Phân bố đuôi dài.** Mức độ được quan tâm giữa các phim chênh lệch rất lớn. 1% phim được đánh giá nhiều nhất chiếm tới 54,8% tổng số lượt đánh giá, trong khi 62% số phim có dưới 10 lượt. Đây là đặc điểm điển hình của dữ liệu gợi ý: mô hình dễ thiên về nhóm phim phổ biến, còn phần lớn danh mục có quá ít tương tác để học được biểu diễn tốt.

![Hình 3](hinh_duoi_dai.png)

**Hình 3.** Số lượt đánh giá của từng phim, sắp xếp giảm dần, trục tung theo thang logarit

**Thể loại.** Bộ dữ liệu sử dụng 19 thể loại cố định, một phim có thể thuộc nhiều thể loại cùng lúc. Phổ biến nhất là Drama với 34.175 phim, Comedy với 23.124 phim và Thriller với 11.823 phim. Ít nhất là Film-Noir với 353 phim và IMAX với 195 phim. Có 7.080 phim, chiếm 8,1% danh mục, chưa được gán thể loại nào.

**Tag.** Tag là văn bản tự do nên rất đa dạng, bao gồm thể loại, cảm nhận, chủ đề, tên diễn viên và cả lỗi chính tả. Toàn bộ 2.000.072 tag do 15.848 người dùng gắn cho 51.323 phim, với 140.979 giá trị khác nhau, còn 131.645 giá trị sau khi chuyển về chữ thường và bỏ khoảng trắng thừa. Các tag phổ biến nhất là sci-fi, atmospheric, action, comedy, funny, surreal, visually appealing, based on a book và twist ending. Hoạt động gắn tag tập trung ở rất ít người dùng: trung vị chỉ 5 tag mỗi người, trong khi 10 người dùng tích cực nhất tạo ra 43,2% tổng số tag.

## 2. Tiền xử lý dữ liệu

Mục tiêu của bước tiền xử lý là chuyển dữ liệu thô thành các chuỗi tương tác theo thời gian của từng người dùng, phục vụ bài toán gợi ý tuần tự, đồng thời xây dựng một vector đặc trưng nội dung cho mỗi phim. Quy trình là tất định: chạy lại trên máy khác cho ra đúng cùng một ánh xạ phim và cùng các tập dữ liệu. Mọi mô hình trong thí nghiệm dùng chung một bộ dữ liệu đã xử lý này để bảo đảm so sánh công bằng.

### 2.1. Chọn tương tác dương

Hệ thống được xây dựng theo hướng phản hồi ngầm: mô hình chỉ cần biết người dùng đã quan tâm tới phim nào, không cần dự đoán điểm số. Một lượt đánh giá được coi là tương tác dương khi điểm đạt từ 4,0 trở lên, các lượt còn lại bị loại. Ngưỡng này giữ lại khoảng một nửa dữ liệu và tách được rõ nhóm phim người dùng thực sự yêu thích.

### 2.2. Cắt dữ liệu theo thời gian

Chỉ những tương tác dương từ ngày 01/01/2020 trở đi được giữ lại. Có ba lý do cho lựa chọn này. Thứ nhất, toàn bộ bộ dữ liệu vượt quá ngân sách tính toán của đồ án, vốn phải huấn luyện và tinh chỉnh nhiều mô hình với nhiều lần lặp. Thứ hai, cắt theo thời gian thay vì lấy mẫu ngẫu nhiên người dùng giữ nguyên tính tuần tự của hành vi. Thứ ba, giai đoạn gần nhất phản ánh sát nhất danh mục phim mà ứng dụng phục vụ. Sau hai bước 2.1 và 2.2, dữ liệu còn 2.293.342 tương tác dương.

### 2.3. Lọc k-core

Phim có quá ít tương tác và người dùng có quá ít lịch sử không cung cấp đủ tín hiệu để học. Bộ lọc k-core được áp dụng lặp đi lặp lại cho tới khi ổn định, sao cho mỗi phim còn ít nhất 10 tương tác và mỗi người dùng còn ít nhất 5 tương tác. Việc lặp là cần thiết vì loại một phim có thể khiến một người dùng rơi xuống dưới ngưỡng và ngược lại. Sau bước này dữ liệu còn 2.216.521 tương tác.

### 2.4. Chia tập theo mốc thời gian

Dữ liệu được chia thành ba tập huấn luyện, kiểm định và kiểm tra theo hai mốc thời gian toàn cục áp dụng chung cho mọi người dùng:

- **Mốc kiểm định** $t_{val}$ là phân vị 90% của thời điểm tương tác, rơi vào ngày 24/04/2023.
- **Mốc kiểm tra** $t_{test}$ là phân vị 95%, rơi vào ngày 29/07/2023.

Tương tác trước $t_{val}$ thuộc tập huấn luyện, tương tác từ $t_{val}$ đến trước $t_{test}$ thuộc tập kiểm định, phần còn lại thuộc tập kiểm tra. Cách chia theo mốc toàn cục mô phỏng đúng tình huống triển khai thực tế, khi mô hình chỉ được học từ quá khứ để dự đoán tương lai, và tránh rò rỉ thông tin tương lai vào quá trình huấn luyện như khi chia ngẫu nhiên hoặc chia theo từng người dùng.

Từ điển phim của mô hình chỉ gồm những phim có tương tác trong tập huấn luyện, được đánh chỉ số từ 1, chỉ số 0 dành cho phần đệm. Các tương tác với phim nằm ngoài từ điển bị loại khỏi tập kiểm định và kiểm tra. Bảng 3 tổng hợp lượng dữ liệu qua từng bước, Bảng 4 mô tả bộ dữ liệu cuối cùng.

**Bảng 3.** Lượng dữ liệu qua các bước tiền xử lý

| Bước | Số tương tác |
|---|---|
| Dữ liệu gốc | 32.000.204 |
| Giữ tương tác dương từ năm 2020 | 2.293.342 |
| Lọc k-core | 2.216.521 |
| Giới hạn trong từ điển phim | 2.212.576 |

**Bảng 4.** Bộ dữ liệu sau tiền xử lý

| Chỉ số | Giá trị |
|---|---|
| Số người dùng | 27.673 |
| Số phim | 9.693 |
| Số tương tác | 2.212.576 |
| Mật độ | 0,82% |
| Tập huấn luyện | 1.994.862 tương tác |
| Tập kiểm định | 109.504 tương tác |
| Tập kiểm tra | 108.210 tương tác |

### 2.5. Đặc trưng nội dung của phim

Ngoài mã định danh, mỗi phim được mô tả bằng một vector đặc trưng nội dung gồm ba thành phần: thể loại, thập niên phát hành và tag. Thành phần nội dung giúp mô hình liên hệ các phim có tính chất giống nhau và là nguồn thông tin duy nhất cho phim mới chưa có tương tác.

**Thể loại.** Chuỗi thể loại của mỗi phim được tách theo dấu gạch đứng. Nhãn biểu thị phim chưa có thể loại bị loại khỏi danh sách vì nó thể hiện dữ liệu bị thiếu chứ không phải một thể loại thực sự. Kết quả là một vector multi-hot 19 chiều, trong đó mỗi chiều ứng với một thể loại và một phim có thể bật đồng thời nhiều chiều. Trong 9.693 phim có 76 phim không có thể loại, vector thể loại của các phim này bằng không.

**Thập niên.** Năm phát hành được trích từ cuối tiêu đề phim bằng biểu thức chính quy, do MovieLens không lưu năm thành một trường riêng. Năm được chia vào tám nhóm và mã hoá one-hot 8 chiều: một nhóm cho các phim trước năm 1960, sáu nhóm ứng với sáu thập niên từ 1960 đến 2019 và một nhóm cho các phim từ năm 2020 trở đi. Thập niên 2010 và nhóm từ 2020 được tách riêng để đặc trưng phân biệt được phim mới phát hành với phim của thập niên trước, vì dữ liệu huấn luyện thuộc giai đoạn 2020–2023 và hai nhóm này gộp lại chiếm tới 40% số phim. Phim không xác định được năm có vector thập niên bằng không. Phân bố được trình bày trong Bảng 5.

**Bảng 5.** Phân bố phim theo nhóm thập niên

| Nhóm | Số phim | Tỷ lệ |
|---|---|---|
| Trước 1960 | 612 | 6,3% |
| 1960–1969 | 372 | 3,8% |
| 1970–1979 | 509 | 5,3% |
| 1980–1989 | 814 | 8,4% |
| 1990–1999 | 1.265 | 13,1% |
| 2000–2009 | 2.197 | 22,7% |
| 2010–2019 | 3.060 | 31,6% |
| Từ 2020 trở đi | 818 | 8,4% |
| Không xác định được năm | 46 | 0,5% |

**Tag.** Tag được biến đổi thành vector TF-IDF qua các bước sau:

1. Chỉ giữ tag có thời điểm trước mốc $t_{val}$ và gắn cho phim thuộc từ điển. Điều kiện về thời điểm bảo đảm đặc trưng không chứa thông tin từ giai đoạn kiểm định và kiểm tra.
2. Chuẩn hoá tag về chữ thường, bỏ khoảng trắng thừa, loại tag rỗng và loại các bản ghi trùng lặp cùng người dùng, cùng phim, cùng tag.
3. Xếp hạng tag theo số phim khác nhau được gắn tag đó và chọn 300 tag đứng đầu làm từ vựng.
4. Với phim $m$ và tag $t$ trong từ vựng, gọi $c_{m,t}$ là số người dùng đã gắn tag $t$ cho phim $m$, $N$ là số phim trong từ điển và $df_t$ là số phim có tag $t$. Trọng số được tính theo công thức

$$w_{m,t} = \log\left(1 + c_{m,t}\right) \cdot \log\frac{N}{df_t}$$

5. Chuẩn hoá vector của mỗi phim theo chuẩn L2 để các phim có nhiều hay ít tag đều có độ lớn như nhau.

Thành phần logarit của tần suất làm giảm ảnh hưởng của những phim được gắn một tag rất nhiều lần, còn thành phần IDF giảm trọng số của các tag quá phổ biến. Sau bước này 9.020 trên 9.693 phim, tương đương 93,1%, có ít nhất một tag trong từ vựng. Các phim còn lại có vector tag bằng không.

**Vector đặc trưng cuối cùng.** Ba thành phần được ghép nối thành một vector 327 chiều cho mỗi phim, gồm 19 chiều thể loại, 8 chiều thập niên và 300 chiều tag. Vector này được giữ cố định trong quá trình huấn luyện. Mô hình học một phép chiếu tuyến tính đưa vector về không gian biểu diễn của phim và kết hợp với embedding định danh, chi tiết được trình bày ở chương mô hình.

## 3. Làm giàu dữ liệu từ TMDB

### 3.1. Mục đích

MovieLens chỉ cung cấp tên, năm phát hành và thể loại của phim, chưa đủ để xây dựng một giao diện người dùng hoàn chỉnh. Để trang chi tiết phim có mô tả nội dung, ảnh, trailer và thông tin đoàn làm phim, hệ thống bổ sung dữ liệu từ The Movie Database, gọi tắt là TMDB.
### 3.2. Nguồn dữ liệu và cách liên kết

TMDB là cơ sở dữ liệu phim mở do cộng đồng đóng góp và cung cấp giao diện lập trình chính thức. Hệ thống thu thập dữ liệu thông qua giao diện lập trình phiên bản 3 của TMDB thay vì cào trang web. Việc liên kết giữa hai nguồn dựa trên mã TMDB có sẵn trong tệp links của MovieLens, nên không cần so khớp theo tên phim và tránh được sai lệch do trùng tên.

### 3.3. Luồng thu thập

Luồng thu thập gồm các bước sau:

1. **Chọn phim cần làm giàu.** Lấy các phim có mã TMDB và chưa có dữ liệu bổ sung, ưu tiên phim có nhiều lượt đánh giá để những phim người dùng hay gặp nhất được làm giàu trước.
2. **Gọi giao diện lập trình.** Mỗi phim chỉ cần một yêu cầu tới điểm truy cập chi tiết phim, kèm tham số gộp thêm danh sách video và danh sách đoàn làm phim vào cùng phản hồi.
3. **Chọn ngôn ngữ.** Mô tả nội dung được yêu cầu bằng tiếng Việt trước, nếu TMDB chưa có bản tiếng Việt thì hệ thống gửi thêm một yêu cầu để lấy bản tiếng Anh.
4. **Trích xuất trường.** Các trường được lấy từ phản hồi theo quy tắc ở Bảng 6.
5. **Kiểm soát tải và lỗi.** Các yêu cầu được gửi bất đồng bộ với tối đa 8 yêu cầu đồng thời. Khi TMDB báo vượt giới hạn tần suất, hệ thống chờ rồi thử lại. Khi phim không tồn tại trên TMDB, phim được đánh dấu đã thử để không gọi lại ở những lần chạy sau.
6. **Lưu bản chụp.** Kết quả được ghi vào cơ sở dữ liệu và xuất thành một bản chụp dạng bảng. Khi triển khai trên máy khác, hệ thống nạp lại từ bản chụp này mà không cần gọi lại TMDB.

**Bảng 6.** Các trường bổ sung từ TMDB

| Trường | Ý nghĩa | Quy tắc lấy |
|---|---|---|
| overview | Mô tả nội dung phim | Ưu tiên tiếng Việt, thiếu thì dùng tiếng Anh |
| poster_path | Ảnh poster | Đường dẫn tương đối, ghép với máy chủ ảnh của TMDB khi hiển thị |
| backdrop_path | Ảnh nền ngang | Như poster |
| trailer_key | Mã video trailer trên YouTube | Chỉ xét video trên YouTube, ưu tiên loại Trailer rồi đến Teaser, ưu tiên video chính thức |
| directors | Đạo diễn | Các thành viên đoàn làm phim có vai trò Director |
| cast | Diễn viên | Tám diễn viên đầu tiên trong danh sách |
| runtime | Thời lượng | Tính bằng phút |

### 3.4. Kết quả

Hệ thống đã làm giàu cho 28.000 phim, bao phủ 99,98% số phim trong từ điển của mô hình. Tỷ lệ phim có dữ liệu ở từng trường được trình bày trong Bảng 7. Trailer là trường thiếu nhiều nhất do nhiều phim cũ hoặc ít phổ biến không có video trên YouTube. Thời lượng phim có trung vị 98 phút, một nửa số phim nằm trong khoảng từ 88 đến 111 phút.

**Bảng 7.** Tỷ lệ phim có dữ liệu theo từng trường

| Trường | Tỷ lệ có dữ liệu |
|---|---|
| Mô tả nội dung | 98,5% |
| Poster | 98,5% |
| Ảnh nền | 97,7% |
| Thời lượng | 98,5% |
| Đạo diễn | 98,5% |
| Diễn viên | 97,4% |
| Trailer | 83,8% |

Theo điều khoản sử dụng của TMDB, ứng dụng ghi rõ nguồn dữ liệu kèm lời tuyên bố rằng sản phẩm dùng giao diện lập trình của TMDB nhưng không được TMDB xác nhận, đặt ở chân trang của mọi trang.

## 4. Thiết kế cơ sở dữ liệu

Cơ sở dữ liệu của ứng dụng lưu danh mục phim, người dùng và mọi tương tác của người dùng với phim. Nguyên tắc thiết kế xuyên suốt là giữ nguyên cấu trúc trường của MovieLens cho dữ liệu đánh giá, tag và phim, đồng thời bổ sung trường nguồn để phân biệt dữ liệu gốc của MovieLens với dữ liệu phát sinh trên ứng dụng. Nhờ đó dữ liệu ứng dụng có thể được xuất ra đúng định dạng MovieLens và nối thẳng vào tập huấn luyện. Phần này trình bày các bảng nghiệp vụ, các bảng phục vụ vòng học liên tục được trình bày ở chương sau.

### 4.1. Mô hình thực thể – liên kết

Hình 4 trình bày mô hình thực thể – liên kết mức khái niệm theo ký hiệu Chen. Hệ thống có hai thực thể chính là người dùng và phim, liên kết với nhau qua năm quan hệ nhiều – nhiều:

- **rates**: người dùng chấm điểm phim, kèm điểm số, thời điểm và nguồn dữ liệu.
- **tags**: người dùng gắn tag cho phim, kèm nội dung tag, thời điểm và nguồn.
- **watchlist**: người dùng thêm phim vào danh sách xem sau.
- **not_interested**: người dùng đánh dấu không quan tâm tới phim.
- **watched**: người dùng đánh dấu đã xem phim.

Thể loại yêu thích của người dùng và thể loại của phim là thuộc tính đa trị, thể hiện bằng hình elip viền kép. Điểm trung bình, số lượt đánh giá và số lượt đánh giá gần đây của phim là thuộc tính dẫn xuất, thể hiện bằng hình elip nét đứt, vì chúng được tính lại từ quan hệ rates.

![Hình 4](erd_khai_niem.png)

**Hình 4.** Mô hình thực thể – liên kết mức khái niệm

### 4.2. Sơ đồ quan hệ

Hình 5 trình bày sơ đồ quan hệ mức vật lý gồm tám bảng. Ý nghĩa của từng bảng được tóm tắt trong Bảng 8.

![Hình 5](erd_vat_ly.png)

**Hình 5.** Sơ đồ quan hệ của cơ sở dữ liệu

**Bảng 8.** Các bảng trong cơ sở dữ liệu

| Bảng | Nội dung | Khoá chính |
|---|---|---|
| users | Tài khoản người dùng ứng dụng | id |
| user_genres | Thể loại yêu thích người dùng chọn khi bắt đầu sử dụng | user_id, genre |
| movies | Danh mục phim, gộp thông tin từ movies.csv, links.csv của MovieLens và dữ liệu làm giàu từ TMDB | id |
| ratings | Lượt chấm điểm, cùng cấu trúc với ratings.csv | user_id, movie_id |
| tags | Tag người dùng gắn cho phim, cùng cấu trúc với tags.csv | id |
| watchlist | Danh sách phim xem sau | user_id, movie_id |
| not_interested | Phim người dùng không quan tâm | user_id, movie_id |
| watched | Phim người dùng đã xem | user_id, movie_id |

Một số quyết định thiết kế đáng chú ý:

- **Gộp phim và liên kết ngoài vào một bảng.** Thông tin của tệp movies, tệp links và dữ liệu TMDB có quan hệ một – một với phim nên được gộp vào bảng movies, tránh phép nối không cần thiết khi hiển thị.
- **Cột nguồn dữ liệu.** Các bảng movies, ratings và tags có cột source nhận giá trị movielens hoặc app, cho phép lọc dữ liệu theo nguồn khi xuất ra huấn luyện.
- **Không ràng buộc khoá ngoại từ ratings và tags tới users.** Người dùng MovieLens chỉ tồn tại dưới dạng mã trong dữ liệu đánh giá, không có tài khoản trong bảng users. Vì vậy trường user_id của hai bảng này chỉ liên kết logic với bảng users, thể hiện bằng nét đứt trên sơ đồ. Mã người dùng ứng dụng được cấp từ một dải riêng, lớn hơn mọi mã của MovieLens, để hai nhóm không trùng nhau.
- **Khoá chính kép cho các bảng trạng thái.** Bảng ratings, watchlist, not_interested và watched dùng cặp người dùng – phim làm khoá chính, bảo đảm mỗi người chỉ có một trạng thái cho mỗi phim. Bảng tags dùng khoá đơn tự tăng vì một người có thể gắn nhiều tag khác nhau cho cùng một phim.
- **Xoá theo dây chuyền.** Khi một phim bị xoá, mọi lượt đánh giá, tag và trạng thái liên quan tới phim đó bị xoá theo nhờ ràng buộc khoá ngoại. Khi người dùng xoá tài khoản, ứng dụng xoá toàn bộ dữ liệu của người dùng ở mọi bảng, kể cả hai bảng ratings và tags vốn không có ràng buộc khoá ngoại tới users.
- **Thời điểm lưu dạng số giây theo giờ UTC**, cùng đơn vị với MovieLens, để dữ liệu ứng dụng và dữ liệu gốc sắp xếp chung được trên một trục thời gian.
- **Thể loại của phim lưu dạng chuỗi phân tách bằng dấu gạch đứng**, giữ nguyên định dạng MovieLens để quá trình xuất dữ liệu không phải biến đổi. Ngược lại, thể loại yêu thích của người dùng được tách thành bảng riêng vì cần truy vấn và cập nhật theo từng thể loại.
