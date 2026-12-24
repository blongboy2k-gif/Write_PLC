# CODESYS V3.5 và Beckhoff TwinCAT 3

Áp dụng cho các hãng dùng nền CODESYS: Schneider M241/M251/M262, WAGO, ifm, Delta AX, Inovance AM... Thư viện và cấu hình phần cứng vẫn theo hãng.

## Cấu trúc
- `PROGRAM` gắn vào Task. `PLC_PRG` (CODESYS) hoặc `MAIN` (TwinCAT) là điểm vào quen thuộc. Không gắn task thì không chạy.
- GVL, `STRUCT`, `ENUM`, FB có method và property.
- Địa chỉ: `bStart AT %I* : BOOL;` (TwinCAT, liên kết trong I/O), `%IX0.0`, `%QX0.0`, `%IW0`.
- Khối mẫu `.st` dùng gần như nguyên văn. Trong IDE, phần khai báo và phần thân nằm ở hai ô riêng; bỏ `END_FUNCTION_BLOCK`.

## ST
- Enum nên có `{attribute 'qualified_only'}` và `{attribute 'strict'}`, dùng `E_State.Idle`.
- `AND`/`OR` có thể tính cả hai vế. Cần dừng sớm (kiểm tra con trỏ rồi mới dùng) thì viết `AND_THEN`/`OR_ELSE`.
- `POINTER`: kiểm tra khác 0. `REFERENCE`: kiểm tra `__ISVALIDREF`. Online change có thể dời địa chỉ: gán lại con trỏ mỗi vòng quét, đừng lưu lâu.
- `VAR_IN_OUT` bắt buộc truyền khi gọi, không có giá trị đầu.
- `MOD` không dùng cho REAL.
- Struct trao đổi với thiết bị khác: chú ý căn lề và `pack_mode`.
- `VAR_TEMP` khởi tạo lại mỗi vòng; `VAR` trong FB và PROGRAM giữ giá trị.

Tên theo kiểu Beckhoff: `b` BOOL, `n` số nguyên, `f` REAL, `s` STRING, `t` TIME, `e` enum, `st` struct, `fb` instance. Dự án có quy ước riêng thì theo dự án.

## Giữ dữ liệu
- CODESYS: `VAR RETAIN`, `VAR PERSISTENT RETAIN`; phụ thuộc phần cứng.
- TwinCAT: `VAR PERSISTENT` lưu khi tắt đúng cách. Mất điện đột ngột cần UPS hoặc NOVRAM, hoặc gọi FB ghi dữ liệu persistent.

## Vòng quét đầu
Cách dùng được ở mọi nơi: biến `InitDone : BOOL;`, đặt TRUE ở cuối thân. TwinCAT còn có `_TaskInfo[...].FirstCycle`.

## Chuyển động (PLCopen)
- Gọi mọi FB `MC_*` mỗi vòng quét, kích bằng cạnh lên của `Execute`.
- Trình tự: `MC_Power` → chờ sẵn sàng → `MC_Home` → `MC_MoveAbsolute`. Kiểm tra `Error` và `CommandAborted` ở mỗi bước.
- Dừng: `MC_Stop` giữ trục chừng nào `Execute` còn TRUE.
- Giới hạn hành trình và mất phản hồi phải được xử lý ở drive và mạch an toàn, không chỉ trong PLC.

## Kiểm tra
- CODESYS: chế độ *Simulation*, thư viện Test Manager. TwinCAT: runtime cục bộ (UmRT), TcUnit.
- TwinCAT: *Check all objects* bắt cả lỗi ở POU chưa được gọi; Build thường thì không.
- Kích hoạt cấu hình TwinCAT khởi động lại runtime của đích: xác nhận đúng AMS Net ID và hỏi người dùng trước.
