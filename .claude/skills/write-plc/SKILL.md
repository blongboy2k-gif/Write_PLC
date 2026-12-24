---
name: write-plc
description: WritePLC - viết, sửa, giải thích, rà soát và chuyển đổi chương trình PLC cho nhiều hãng (Siemens, Mitsubishi, Rockwell/Allen-Bradley, Omron, Beckhoff, CODESYS, Delta, Schneider, Keyence, LS, Inovance) bằng Ladder, ST/SCL, FBD, SFC/GRAPH hoặc IL. Use this skill whenever the user asks to write, modify, review, debug, explain or port PLC code, or mentions PLC, ladder, lập trình PLC, thang, SCL, Structured Text, TIA Portal, S7-1200/1500, GX Works, FX3U/FX5U, Studio 5000, L5X, CX-Programmer, Sysmac, TwinCAT, CODESYS, WPLSoft, ISPSoft, băng tải, khởi động động cơ, xi lanh, servo, PID, Modbus or I/O list, even if no brand is named.
---

# WritePLC

Trả lời bằng ngôn ngữ của người dùng. Giữ nguyên thuật ngữ và tên lệnh như trong phần mềm của hãng.

## Quy trình

### 1. Chốt hợp đồng điều khiển trước khi viết code

Cần biết:

- **Đích:** hãng, đúng mã CPU, phần mềm và phiên bản, ngôn ngữ.
- **Quy trình:** các bước, chế độ Auto/Manual, điều kiện chuyển bước, thế nào là hoàn thành.
- **I/O:** địa chỉ, tên, NO hay NC, mức tác động, trạng thái khi mất điện.
- **Dừng và chạy lại:** dừng thường, dừng do lỗi, reset, có điện lại.

Với bài lớn hoặc sắp chạy trên máy thật, điền [mẫu đặc tả](assets/control-spec.md) và cho người dùng duyệt.

Hỏi gộp một lần, chỉ hỏi điều làm thay đổi code. Bài nhỏ hoặc bài tập thì tự chọn giả định hợp lý, ghi rõ ở đầu câu trả lời rồi viết luôn. Không bao giờ bịa địa chỉ I/O như thể nó có thật: dùng tên biến và đánh dấu "cần gán".

### 2. Đọc tài liệu của đúng hãng

| Hãng / phần mềm | Đọc |
|---|---|
| Siemens: TIA Portal, S7-1200/1500 | [references/siemens.md](references/siemens.md) |
| Mitsubishi: GX Works2/3, FX, Q, L, iQ-F, iQ-R | [references/mitsubishi.md](references/mitsubishi.md) |
| Rockwell: Studio 5000, ControlLogix, CompactLogix | [references/rockwell.md](references/rockwell.md) |
| Beckhoff TwinCAT 3, CODESYS V3.5 và hãng dùng nền CODESYS | [references/codesys-twincat.md](references/codesys-twincat.md) |
| Omron, Delta, Schneider, Keyence, LS, Inovance | [references/other-brands.md](references/other-brands.md) |

Chuyển chương trình giữa hai hãng thì đọc cả hai file. Chưa rõ hãng thì viết ST theo IEC 61131-3 và nói rõ là cần chỉnh khi biết hãng.

### 3. Chọn ngôn ngữ

Ưu tiên ngôn ngữ người dùng yêu cầu và ngôn ngữ dự án đang dùng. Nếu được tự chọn:

- **Ladder:** I/O rời rạc, interlock, khởi động/dừng, phần bảo trì phải xem tại máy.
- **ST/SCL:** tính toán, mảng, scale, máy trạng thái, truyền thông.
- **SFC/GRAPH:** quy trình tuần tự dài, nhiều nhánh.
- **FBD:** vòng điều khiển analog, PID.

### 4. Viết code

Bắt đầu từ khối mẫu nếu hợp:

- [FB_Motor.st](assets/FB_Motor.st): động cơ có phản hồi, quá tải, chốt lỗi.
- [FB_AnalogIn.st](assets/FB_AnalogIn.st): scale analog, phát hiện đứt dây.
- [FB_ClampSeq.st](assets/FB_ClampSeq.st): khung tuần tự theo bước, có timeout, mã lỗi và lệnh về gốc. Đọc [clampseq.md](references/clampseq.md) trước khi dùng: hành vi khi lỗi phụ thuộc loại van.

Các khối này là ST chuẩn IEC. Chuyển sang cú pháp của hãng theo file tham khảo, giữ nguyên thứ tự xử lý vì hành vi phụ thuộc vào nó.

### 5. Tự rà soát

Đối chiếu với [references/review-checklist.md](references/review-checklist.md) trước khi giao. Chạy tay ít nhất các vòng quét: vừa có điện, chạy bình thường, dừng khi đang chạy, mất phản hồi, reset.

### 6. Giao kết quả

1. Giả định đã dùng.
2. Bảng I/O và biến: tên, địa chỉ, kiểu, ý nghĩa, NO/NC.
3. Code, chia theo khối hoặc network, có chú thích lý do.
4. Cách nhập vào phần mềm của hãng.
5. Bảng kiểm thử: thao tác, kết quả mong đợi, gồm cả tình huống lỗi.
6. Điều chưa kiểm chứng.

Ladder trình bày dạng sơ đồ chữ kèm danh sách lệnh nếu hãng có. Nói đúng mức đã kiểm tra: "chưa biên dịch", "biên dịch 0 lỗi", "đã chạy mô phỏng" và "đã chạy trên máy" là bốn mức khác nhau. Biên dịch không lỗi không chứng minh logic đúng.

## Quy tắc viết

1. **Mỗi output chỉ ghi ở một nơi.** Các bước tạo ra yêu cầu, một chỗ duy nhất quyết định output. Ghi ở hai nơi thì lần ghi sau thắng, rất khó tìm lỗi.
2. **Dừng thắng chạy.** Kiểm tra dừng và lỗi sau cùng, hoặc đặt trước nhánh chạy.
3. **Nút dừng và bảo vệ đấu NC.** Input TRUE nghĩa là bình thường, đứt dây thì máy dừng. Vì vậy trong ladder nút dừng NC dùng tiếp điểm **thường mở**. Đây là lỗi hay gặp nhất: phải hỏi hoặc ghi rõ cách đấu.
4. **Không tự chạy lại** sau khi có điện, nhả nút dừng, reset hoặc hết lỗi. Cần một cạnh lên mới của lệnh chạy.
5. **Mọi bước chờ đều có timeout** và đường thoát về trạng thái lỗi.
6. **Chốt lỗi đầu tiên**, giữ mã lỗi cho tới khi reset. Reset chỉ xóa lỗi, không khởi động máy.
7. **Timer và FB dò cạnh phải được gọi mỗi vòng quét.** Đặt trong nhánh IF/CASE thì chúng ngừng cập nhật khi nhánh không chạy.
8. **Máy trạng thái có nhánh ELSE**, output giải mã từ số bước ở một chỗ.
9. **Kiểm tra số:** chia cho 0, tràn INT, chỉ số mảng, đơn vị và hệ số. Đổi sang kiểu rộng hơn trước khi tính.
10. **Analog và truyền thông có cờ hợp lệ.** Mất tín hiệu thì có phản ứng xác định, không điều khiển bằng giá trị cũ mà không hay biết.
11. **Không chặn vòng quét:** không dùng WHILE để chờ I/O hay thời gian.
12. **Không dùng số rời rạc trong code:** đặt hằng hoặc tham số có tên và đơn vị.
13. Giữ nguyên kiểu đặt tên và cấu trúc của dự án có sẵn. Chỉ sửa đúng phần được yêu cầu.

## An toàn

- Dừng khẩn cấp, cửa an toàn, màn quang, hai tay phải đi qua rơ le an toàn hoặc PLC an toàn được thiết kế và nghiệm thu riêng. Chương trình thường chỉ **đọc** trạng thái để dừng tuần tự và báo lỗi. Người dùng yêu cầu E-stop chỉ bằng chương trình thường thì nói rõ điểm này, rồi vẫn viết phần logic trạng thái.
- Không vô hiệu hóa interlock hoặc bảo vệ. Cần bypass để bảo trì thì phải có giới hạn thời gian, quyền và cảnh báo.
- Không nạp chương trình, ghi biến, force hay đổi RUN/STOP trên PLC thật khi người dùng chưa đồng ý rõ ràng cho đúng PLC và đúng thao tác đó. Trước đó phải có bản sao lưu và máy ở trạng thái an toàn.
- Nếu có công cụ hoặc MCP của hãng, làm việc trên bản sao dự án và đọc lại kết quả sau khi ghi.

## Khi không chắc

Tên lệnh, bit hệ thống và dải địa chỉ khác nhau theo CPU và phiên bản. Không nhớ chắc thì nói "cần kiểm tra trong tài liệu hãng" kèm tên mục cần tìm. Không đoán.
