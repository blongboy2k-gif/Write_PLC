# Mitsubishi: GX Works2, GX Works3

## Chọn phần mềm
| CPU | Phần mềm |
|---|---|
| FX3U, FX3G, Q, L | GX Works2 |
| FX5U, FX5UC, FX5UJ, FX5S (iQ-F), iQ-R | GX Works3 |

## Địa chỉ
- **FX và iQ-F: X/Y là bát phân.** Sau `X7` là `X10`. Không có `X8`, `X9`.
- **Q, L, iQ-R: X/Y là thập lục phân.** Sau `X9` là `XA`.
- `M` bit nội, `D` thanh ghi 16-bit, `T` timer, `C` bộ đếm. `B`/`W` dùng thập lục phân.
- Giá trị 32-bit chiếm hai thanh ghi: `D100` dùng cả `D101`.
- `K10` là số thập phân, `H0A` là hex, `E1.5` là số thực.

## Bit hệ thống
| Ý nghĩa | FX3 | iQ-F, Q, L, iQ-R |
|---|---|---|
| Luôn ON | M8000 | SM400 |
| ON một vòng quét khi vào RUN | M8002 | SM402 |
| Xung 1 giây | M8013 | SM412 |

FX5U có thêm bit tương thích `SM8000`, `SM8002`, `SM8013`.

## Timer
- **FX3U:** đơn vị tùy số timer. `T0-T199` 100 ms, `T200-T245` 10 ms, `T246-T249` 1 ms có nhớ, `T250-T255` 100 ms có nhớ. `OUT T0 K50` là 5 giây.
- **iQ-F, iQ-R:** đơn vị tùy lệnh: `OUT T` 100 ms, `OUTH T` 10 ms, `OUTHS T` 1 ms (mặc định; `OUTHS` không có trên mọi CPU).
- **Q, L:** `OUT T` và `OUTH T`, đơn vị chỉnh được trong tham số PLC. Kiểm tra trước khi tính.
- Timer có nhớ và bộ đếm phải `RST`.

## Vùng nhớ khi mất điện
FX3U, mặc định:

| Vùng | Không giữ | Giữ, đổi được bằng tham số | Giữ cố định, không đổi được |
|---|---|---|---|
| `M` | M0-M499 | M500-M1023 | M1024-M7679 |
| `D` | D0-D199 | D200-D511 | D512-D7999 |

iQ-F/iQ-R/Q/L: theo cấu hình latch trong tham số. Đừng đặt bit chạy máy vào vùng này.

FX3U dự án có nhãn (label): trình biên dịch mặc định tự dùng `M3840-M7679` và `D512-D999`. Đừng gán tay vào đây. Dải này có thể đã đổi trong dự án: xem **Tool > Device/Label Automatic-Assign Setting**.

**Nguy hiểm: nhãn tự gán có thể còn giá trị cũ khi có điện lại.** Dải mặc định trên nằm trọn trong vùng giữ cố định. FXCPU không hỗ trợ `VAR_RETAIN`, nên bảng nhãn không cho thấy điều này. Biến trong FB như `RunOut`, `InitDone` hay số bước có thể còn giá trị trước khi mất điện, và `InitDone` không còn nhận ra vòng quét đầu.

- Đưa `M8002` vào FB và dùng nó để ép output tắt ngay vòng quét đầu. `FB_Motor` có sẵn ngõ vào `FirstScan`: gọi với `FirstScan := M8002`. Quên nối thì động cơ có thể tự chạy lại.
- Gọi FB ở mọi vòng quét, kể cả vòng đầu. Không đặt trong `IF`, `CJ` hay chương trình con gọi có điều kiện.
- `FB_ClampSeq` cũng vậy, vì `StepNo` có thể còn giữ bước cũ: gọi với `FirstScan := M8002`. Bản khối nào chưa có ngõ vào `FirstScan` thì chưa dùng được trên FX3U.
- Thử trên máy hoặc bàn thử: đang chạy thì ngắt điện PLC, cấp lại. Output phải tắt cho tới khi nhấn chạy lại. Lặp lại với STOP rồi RUN.

## Ladder và danh sách lệnh
Khởi động/dừng, nút dừng NC tại `X1` (TRUE = chưa bấm), quá tải NC tại `X2`. `M0` = nút chạy đã nhả ở vòng quét trước, chọn bit không giữ khi mất điện:

```
 X0    M0        X1    X2    SM402
-| |---| |--+----| |---| |----|/|----( Y0 )
 Y0         |
-| |--------+

 X0
-|/|---------------------------------( M0 )
```

```
LD   X0
AND  M0
OR   Y0
AND  X1
AND  X2
ANI  SM402
OUT  Y0
LDI  X0
OUT  M0
```

FX3 dùng `M8002` thay `SM402`. Nhánh `M0` phải đứng **sau** nhánh `Y0`.

**Cảnh báo:** không rút gọn thành `LD X0`, `OR Y0`, `AND X1`... Mạch đó tự chạy lại nếu nút chạy vẫn được giữ khi nhả nút dừng, khi quá tải hồi phục hoặc khi vào RUN. Mẫu trên bắt buộc nhả nút chạy rồi nhấn lại; `SM402` ngắt tự giữ ở vòng quét đầu.

Lệnh hay dùng: `PLS`/`PLF` xung cạnh, `LDP`/`LDF` tiếp điểm cạnh, `SET`/`RST`, `MOV`, `DMOV` 32-bit, hậu tố `P` chạy một lần theo cạnh (`MOVP`). `INC D0` không có `P` sẽ tăng mỗi vòng quét.

Cuộn dây kép: cùng `OUT Y0` ở hai nơi thì lần sau thắng. Gom điều kiện vào một chỗ.

## Tuần tự
- `STL`/`RET` với `S` trên FX, hoặc thanh ghi bước (`MOV K10 D0`, so sánh `= D0 K10`) dùng được trên mọi dòng.
- Với thanh ghi bước: phần chuyển bước ở trên, phần output ở dưới cùng, mỗi output một cuộn.

## ST
- Dùng nhãn có kiểu (`INT`, `DINT`, `REAL`, `BOOL`). FX đời cũ có thể không hỗ trợ `REAL`.
- FB `TON`, `R_TRIG`: khai báo instance trong bảng nhãn, rồi gọi `tonWait(IN := a, PT := T#5s, Q => b);`.
- GX Works2 cũng có `OUT_T(điều_kiện, TC0, 50);`, đọc tiếp điểm bằng `TS0`.
- GX Works2: tên nhãn tối đa 32 ký tự; một số tên như `Stop` bị từ chối (C5054). Dùng `StopReq`.
- Trong GX Works, nhãn khai báo ở bảng nhãn. Khối mẫu `.st` cần tách phần `VAR` vào bảng, chỉ dán phần thân.
- Bản GX Works2 không nhận chú thích `//` ở mọi chỗ: dùng `(* ... *)`.
- Ghi một output ở nhiều nhánh ST gây cảnh báo cuộn dây kép (C9300). Tính vào biến tạm, gán output một lần ở cuối.

## Mô đun thông minh
Truy cập bộ nhớ đệm: `U0\G100`, hoặc `FROM`/`TO` trên FX. Ưu tiên mô đun FB hoặc nhãn do phần mềm tạo.

## Hay gặp khi chuyển FX3 sang FX5
Đổi `M8xxx` sang `SM`, cách chọn đơn vị timer, vùng giữ khi mất điện, lệnh phát xung và truyền thông. Phải thử lại phần định vị.
