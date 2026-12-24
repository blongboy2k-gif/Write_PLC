# Omron, Delta, Schneider, Keyence, LS, Inovance

Các mục có dấu **[KT]** thay đổi theo dòng máy: kiểm tra trong tài liệu của đúng CPU trước khi dùng.

## Omron

### CX-Programmer (CP1, CP2, CJ, CS)
- Địa chỉ: CIO `0.00`, `100.00` (output tùy dòng), `W0.00` nội, `H0.00` giữ khi mất điện, `D0` dữ liệu. Bit 00 đến 15.
- Bit hệ thống theo tên: `P_On`, `P_Off`, `P_First_Cycle`, `P_1s`.
- `TIM 0 #50` là 5,0 giây (đơn vị 100 ms). Timer **đếm lùi** từ giá trị đặt về 0. Mặc định BCD (`#`); dự án chọn kiểu nhị phân thì dùng `TIMX` với `&`.
- Mỗi số timer/bộ đếm chỉ dùng một lần: timer và bộ đếm có vùng số riêng, nhưng các lệnh timer dùng chung số.
- `KEEP`, `DIFU`, `DIFD`, `MOV`, biến thể `@` chạy một lần theo cạnh. Toán BCD và nhị phân là lệnh khác nhau (`+B`, `+`).

### Sysmac Studio (NX, NJ)
- Dựa trên biến và IEC 61131-3; gần với `codesys-twincat.md` về ST. I/O gán biến trong *I/O Map*.
- Kiểu dữ liệu chặt, đổi kiểu bằng hàm (`INT_TO_REAL`).
- Chuyển động dùng `MC_*` theo PLCopen với trục là biến hệ thống.
- Bit vòng quét đầu: dùng biến hệ thống của CPU **[KT]** hoặc `InitDone`.

## Delta

- **DVP (WPLSoft, ISPSoft):** gần với FX. X/Y **bát phân**, `M`, `D`, `T`, `C`, `S`. `M1000` luôn ON, `M1002` xung vòng quét đầu. Lệnh timer là `TMR T0 K50` (T0 thường là 100 ms **[KT]**), bộ đếm `CNT`.
- **AS (ISPSoft, DIADesigner):** I/O dạng `X0.0`, `Y0.0`, `D0`. Bit hệ thống nhóm `SM` **[KT]**. Không dùng địa chỉ DVP cho AS.
- **AX (DIADesigner-AX):** nền CODESYS, đọc `codesys-twincat.md`. DIADesigner thường và DIADesigner-AX là hai phần mềm khác nhau.
- `DVP14SS2`, `DVP28SV`, `DVP12SE`... khác nhau về vùng nhớ và lệnh: hỏi đúng mã.

## Schneider

- **M221 (Machine Expert - Basic):** `%I0.0`, `%Q0.0`, `%M0`, `%MW0`, `%TM0` timer, `%C0` bộ đếm. `%S13` là bit vòng quét đầu ở RUN **[KT]**. Ladder/IL, không có FB kiểu IEC đầy đủ.
- **M241, M251, M262 (Machine Expert):** nền CODESYS, đọc `codesys-twincat.md`.
- **M340, M580 (Control Expert):** ST/LD/FBD/SFC, EFB `TON`, kiểu dẫn xuất DFB. Địa chỉ `%I0.1.0` theo rack.slot.kênh.

## Keyence (KV Studio)
- `R` I/O và rơ le nội, `MR`, `LR` (có nhớ), `DM` dữ liệu, `T`, `C`. Số kênh/bit của `R` tăng theo nhóm 00 đến 15.
- `CR2002` luôn ON, `CR2008` ON một vòng quét khi vào RUN **[KT]**.
- Ký hiệu timer và đơn vị khác nhau theo lệnh **[KT]**.

## LS Electric (XG5000)
- `P` I/O, `M` nội, `K` có nhớ, `D` dữ liệu, `T`, `C`. Chữ số cuối của địa chỉ bit là hex (`P0000A`).
- Cờ hệ thống theo tên: `_ON`, `_1ON` (vòng quét đầu), `_T1S`.
- XGK/XGB dùng địa chỉ trực tiếp; XGI và một số XGB dùng IEC (`%IX0.0.0`).

## Inovance
- **H3U và dòng tương thích:** gần với FX3U, đọc `mitsubishi.md` nhưng kiểm tra lệnh định vị và truyền thông.
- **H5U, Easy (AutoShop):** X/Y bát phân, có biến, FB và `MC_*`.
- **AM (InoProShop):** nền CODESYS.

## Hãng khác
Hỏi phần mềm lập trình và một đoạn chương trình mẫu, viết theo mẫu đó. Nhiều hãng nhỏ tương thích lệnh FX hoặc dùng nền CODESYS, nhưng phải xác nhận trước.
