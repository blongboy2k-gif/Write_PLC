# Danh sách rà soát

Dùng khi tự kiểm tra code vừa viết hoặc khi người dùng nhờ rà soát. Báo cáo theo mức: **Nguy hiểm** (có thể gây chuyển động ngoài ý muốn, mất dừng), **Lỗi** (chạy sai), **Nên sửa**. Mỗi mục nêu vị trí, tình huống cụ thể gây lỗi và cách sửa. Không báo lỗi khi mới chỉ nghi ngờ: ghi là "cần kiểm tra".

## Dừng và khởi động
- [ ] Nút dừng, quá tải, mạch an toàn: logic khớp với cách đấu NO/NC thực tế?
- [ ] Dừng có tác dụng ở mọi bước và mọi chế độ, trong một vòng quét?
- [ ] Giữ nút chạy lúc bật điện, lúc nhả dừng, lúc reset: máy có tự chạy không?
- [ ] Bit SET/latch và vùng nhớ lưu trữ có được xóa khi khởi động lại nếu cần?
- [ ] Đổi Auto/Manual giữa chừng: output nào còn giữ?

## Output
- [ ] Mỗi output chỉ một nơi ghi (tìm bằng cross reference), kể cả ghi từ HMI hoặc truyền thông?
- [ ] Cặp đối nghịch (thuận/nghịch, tiến/lùi) có interlock trong code **và** phần cứng, có thời gian trễ khi đảo?
- [ ] Rời một bước thì output của bước đó tắt?

## Tuần tự
- [ ] Mỗi bước chờ có timeout và đường thoát?
- [ ] Lỗi ở từng bước, kể cả lưng chừng hành trình: sau reset có đường về gốc theo lệnh người vận hành?
- [ ] Có bước không tới được hoặc không ra được?
- [ ] Số bước không hợp lệ được xử lý?
- [ ] Hai cảm biến đối nghịch cùng bật được coi là lỗi?
- [ ] Một vòng quét có thể nhảy qua nhiều bước ngoài ý muốn?

## Timer, bộ đếm, cạnh
- [ ] Timer và dò cạnh được gọi mỗi vòng quét, mỗi nơi dùng một instance riêng?
- [ ] Timer được reset trước lần dùng sau? Đơn vị thời gian đúng?
- [ ] Bộ đếm đếm theo cạnh, không đếm mỗi vòng quét? Có giới hạn tràn?
- [ ] Xung ngắn hơn vòng quét hoặc thời gian lọc input dùng ngắt/bộ đếm tốc độ cao?

## Số và dữ liệu
- [ ] Chia cho 0, tràn khi nhân INT, trừ số không dấu?
- [ ] So sánh REAL bằng khoảng sai số, không dùng dấu bằng?
- [ ] Chỉ số mảng nằm trong giới hạn, kể cả khi đến từ HMI?
- [ ] Biến tạm được ghi trước khi đọc trên mọi nhánh?
- [ ] Dữ liệu 32-bit không chồng lên thanh ghi khác?

## Analog và truyền thông
- [ ] Dải số đếm đúng với mô đun? Phát hiện đứt dây/quá dải?
- [ ] PID: giới hạn output, chống tích phân bão hòa, chuyển Manual/Auto êm, gọi theo chu kỳ cố định?
- [ ] Truyền thông: timeout, thử lại, cờ hợp lệ, phản ứng khi mất kết nối?
- [ ] Tham số từ HMI/SCADA được kiểm tra min/max trong PLC?
- [ ] Thứ tự byte/word đúng khi trao đổi giữa hai hãng?

## Mạng và truy cập
- [ ] Dịch vụ không dùng đã tắt? Modbus TCP và các giao thức không xác thực nằm trong mạng riêng?
- [ ] CPU có mật khẩu/phân quyền phù hợp?

## Bảo trì
- [ ] Tên biến có nghĩa, có đơn vị? Chú thích nói lý do?
- [ ] Mã lỗi cho biết bước và nguyên nhân?
- [ ] Khối quá dài (khoảng trên 250 dòng ST hoặc 20 network) nên tách?
