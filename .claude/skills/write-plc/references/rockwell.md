# Rockwell / Allen-Bradley: Studio 5000 (ControlLogix, CompactLogix)

Micro800 dùng Connected Components Workbench, tập lệnh và cú pháp khác: không dùng file L5X ở đây. SLC-500/PLC-5 dùng địa chỉ file (`N7:0`, `B3:0/0`, `T4:0`).

## Cấu trúc
- Task → Program → Routine. `MainRoutine` gọi routine khác bằng `JSR`. Routine không được gọi thì không chạy.
- Bộ nhớ theo **tag**: controller scope hoặc program scope. Dùng **UDT** cho dữ liệu, **AOI** cho khối dùng lại.
- I/O cập nhật **không đồng bộ** với vòng quét. Chép input vào tag đệm ở đầu và ghi output ở cuối để giá trị ổn định trong một vòng.
- Địa chỉ I/O: `Local:1:I.Data.0`; tạo alias tag có nghĩa, không dùng địa chỉ thô trong logic.

## Ladder
| Lệnh | Ghi nhớ |
|---|---|
| `XIC` / `XIO` | Kiểm tra bit bằng 1 / bằng 0 |
| `OTE` | Không giữ, tắt khi prescan |
| `OTL` / `OTU` | **Giữ cả khi mất điện hoặc PROG → RUN.** Hạn chế dùng cho output |
| `ONS` | Xung một vòng, mỗi lệnh một bit nhớ riêng |
| `TON` | `.PRE`, `.ACC` đơn vị ms; `.DN` xong, `.TT` đang đếm |
| `RTO`, `CTU` | Cần `RES` |

`S:FS` là bit vòng quét đầu.

Khởi động/dừng, `Stop_OK` và `OL_OK` đấu NC (TRUE = bình thường), `Start_ONS` là BOOL chỉ dùng cho lệnh `ONS` này, viết dạng neutral text:

```
[XIC(Start_PB)ONS(Start_ONS) ,XIC(Motor_Run) ]XIC(Stop_OK)XIC(OL_OK)OTE(Motor_Run);
```

**Cảnh báo:** không bỏ `ONS`. Thiếu nó, máy tự chạy lại nếu nút chạy vẫn được giữ khi nhả nút dừng, khi quá tải hồi phục hoặc khi vào RUN. Đặt `ONS` trong nhánh nút chạy, **trước** `Stop_OK` và `OL_OK`: đặt sau thì nhả nút dừng lại tạo ra xung mới. Prescan đặt sẵn bit nhớ của `ONS` nên giữ nút lúc vào RUN không tạo xung.

## ST
- Gán `:=`. Tag trong ST giữ giá trị cuối; không tự tắt như `OTE`. Phải gán đủ cả hai nhánh.
- Timer trong ST: `TONR` với tag kiểu `FBD_TIMER`:

```
Fb_Tmr.PRE := 2000;                 // ms
Fb_Tmr.TimerEnable := Motor_Run AND NOT Motor_Fb;
TONR(Fb_Tmr);
IF Fb_Tmr.DN THEN Motor_Fault := 1; END_IF;
```

- Dò cạnh: `OSRI` với tag kiểu `FBD_ONESHOT`, hoặc tự nhớ giá trị vòng trước.
- Không có kiểu `TIME`, `R_TRIG`, `TON` dạng IEC. Khối mẫu `.st` phải viết lại thành AOI: tham số và local tag khai báo trong AOI, thời gian là DINT tính bằng ms.

## AOI
- Tham số InOut truyền tham chiếu (bắt buộc với UDT, mảng). Input/Output truyền giá trị.
- Có routine Prescan và EnableInFalse: xác định rõ output ra sao khi rung sai.
- Sửa AOI không làm online được: phải nạp lại.

## L5X
Dùng để nhập routine, AOI, UDT dạng XML. Cách an toàn: xuất một phần tử thật từ dự án của người dùng làm khung (đúng phiên bản phần mềm), sửa phần nội dung, rồi nhập vào **bản sao** dự án. Đừng tự dựng toàn bộ header theo trí nhớ.

## Lỗi hay gặp
- Watchdog task quá hạn (Major Fault Type 6 Code 1): vòng lặp quá dài hoặc task quá nhiều.
- Chỉ số mảng ngoài phạm vi (Type 4 Code 20): kiểm tra chỉ số trước khi dùng.
- Đường dẫn truyền thông: đúng slot CPU trên ControlLogix, CompactLogix thường là slot 0.
