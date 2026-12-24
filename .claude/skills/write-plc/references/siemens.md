# Siemens: S7-1200/1500, TIA Portal

## Cấu trúc
- **OB1** gọi các khối. **OB100** chạy một lần khi khởi động. **OB30 trở lên** là ngắt chu kỳ, dùng cho PID.
- **FB + instance DB** cho thứ có trạng thái (động cơ, van, tuần tự). **FC** cho tính toán không nhớ. **UDT** cho dữ liệu lặp lại.
- FB nằm trong FB khác thì khai báo trong `VAR` (multi-instance), đỡ nhiều DB.
- Dùng *Optimized block access* và truy cập theo tên. Chỉ tắt khi đối tác cần địa chỉ tuyệt đối (PUT/GET, một số thiết bị Modbus).
- Bit vòng quét đầu (FirstScan) và xung nhịp chỉ có khi bật *System and clock memory* trong cấu hình CPU. Nếu không chắc, dùng OB100.

## Địa chỉ
`%I0.0`, `%Q0.0`, `%IW64`, `%M10.0`, `%MW20`, `%DB1.DBX0.0` (DB không tối ưu). Bit 0 đến 7, không có `%I0.8`.
`MW20` và `MW21` chồng nhau; word dùng địa chỉ chẵn, DWord cách nhau 4 byte.

## SCL
- Biến cục bộ có `#`, tên khối và tag toàn cục trong ngoặc kép: `#Run`, `"FB_Motor"`.
- Hằng REAL cần dấu chấm: `0.0`. Hàm trả giá trị qua tên của chính nó: `#FC_Scale := ...;`.
- Tham số có tên: `LIMIT(MN := 0.0, IN := #x, MX := 100.0)`.
- Tên không phân biệt hoa thường. Tránh đặt tên trùng kiểu dữ liệu hoặc từ khóa (`Dt`, `Ref`, `Tod`).
- Timer IEC: khai báo `tmr : TON_TIME;`, gọi `#tmr(IN := #a, PT := T#5s, Q => #b);`.
- Dò cạnh: khai báo `R_TRIG`, gọi mỗi vòng quét.

Mẫu file nguồn `.scl` (nhập qua *External source files*, rồi *Generate blocks from source*):

```scl
FUNCTION_BLOCK "FB_StartStop"
{ S7_Optimized_Access := 'TRUE' }
VERSION : 0.1
   VAR_INPUT
      StartCmd : Bool;
      StopOk : Bool;       // nút dừng NC: TRUE = chưa bấm
      OverloadOk : Bool;
   END_VAR
   VAR_OUTPUT
      RunOut : Bool;
   END_VAR
   VAR
      StartReleased : Bool;   // nút chạy đã nhả ở vòng quét trước, không đặt Retain
   END_VAR
BEGIN
   #RunOut := ((#StartCmd AND #StartReleased) OR #RunOut) AND #StopOk AND #OverloadOk;
   #StartReleased := NOT #StartCmd;   // phải đứng sau dòng RunOut
END_FUNCTION_BLOCK
```

Trong file nguồn, khối được gọi phải đứng trước khối gọi nó. Cần phản hồi chạy và chốt lỗi thì dùng logic của `FB_Motor`.

**Cảnh báo:** không bỏ `StartReleased`, ở cả SCL và Ladder. Thiếu nó, máy tự chạy lại nếu nút chạy vẫn được giữ khi nhả nút dừng, khi quá tải hồi phục hoặc khi có điện. Không đặt `RunOut`, `StartReleased` hay tag tương ứng vào vùng Retain.

## Ladder
Trình bày theo network. Nút dừng NC dùng tiếp điểm thường mở. `"StartReleased"` là bit M không giữ khi mất điện, network 2 phải đứng sau network 1:

```
Network 1: Động cơ băng tải
   "Start"   "StartReleased"      "StopOk"    "OverloadOk"      "Motor"
----| |------------| |-------+-------| |----------| |-------------( )---
   "Motor"                   |
----| |----------------------+

Network 2: Nhớ nút chạy đã nhả
   "Start"                                              "StartReleased"
----|/|-----------------------------------------------------------( )---
```

## Analog
Mô đun S7-1200/1500: dải danh định 0 đến 27648 (đơn cực), -27648 đến 27648 (lưỡng cực). Đứt dây/quá dải thường cho 32767 hoặc -32768, tùy mô đun và cấu hình chẩn đoán. Dùng `NORM_X` rồi `SCALE_X`, hoặc `FB_AnalogIn`.

## PID
`PID_Compact` gọi trong ngắt chu kỳ (OB30...), không gọi trong OB1. Chế độ mặc định sau khi tạo có thể không phải Automatic: đặt `Mode` và `ModeActivate`.

## Hay gặp
- Đổi giao diện hoặc biến tĩnh của FB làm instance DB bị khởi tạo lại khi nạp, mất giá trị cũ. Báo trước cho người dùng.
- `VAR_TEMP` chưa ghi mà đọc là giá trị rác.
- `MOVE_BLK` tính theo số phần tử, không theo byte; kiểm tra ENO.
- Code S7-300/400 (con trỏ ANY, `BLKMOV`, timer S5) cần viết lại khi chuyển sang 1200/1500.
- Chương trình F (safety): chương trình thường không được ghi vào F-DB. Không tự sửa phần F.

## Công cụ
TIA Openness (cần TIA Portal, quyền nhóm người dùng `Siemens TIA Openness`), PLCSIM, PLCSIM Advanced. Xem dự án trong `sources.md`.
