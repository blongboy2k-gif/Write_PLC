# HANDOFF: Write_PLC

Cập nhật: 2026-12-24, theo `main` tại commit `5872341`. Trả lời người dùng bằng tiếng Việt.

## Trạng thái hiện tại
- Repo: https://github.com/blongboy2k-gif/Write_PLC. Nội dung chính là skill **WritePLC** (`.claude/skills/write-plc/`), giúp Claude viết và rà soát chương trình PLC cho nhiều hãng, kèm ba khối ST mẫu.
- PLC đang dùng: **Mitsubishi FX3U**, phần mềm tương ứng là GX Works2. Ưu tiên dòng này.
- PR 1 đến 4 đã merge vào `main`. Không có việc nào dở dang.
- `python tests/run_tests.py`: **76/76 đạt** (chạy lại trên commit trên). Chỉ cần Python 3.8 trở lên.
- **Mới chỉ là mô phỏng.** Chưa biên dịch trong GX Works2, chưa chạy trên PLC thật. Chưa có chương trình nào viết cho máy cụ thể.

## Các file đã sửa
Đường dẫn trong bảng, trừ `tests/` và `README.md`, tính từ `.claude/skills/write-plc/`.

| File | Thay đổi | PR |
|---|---|---|
| `references/mitsubishi.md`, `rockwell.md`, `siemens.md` | Ví dụ khởi động/dừng buộc nhấn nút chạy mới sau khi dừng | 1 |
| `assets/FB_ClampSeq.st` | Thêm về gốc (`HomeCmd`, `HomeOk`, bước 40), `FaultCode` 1 đến 6, `FirstScan`, báo lỗi khi mất `AtExt` lúc giữ kẹp | 2 |
| `references/clampseq.md` (mới) | Mã lỗi, cách phục hồi, giả định về van và cảm biến | 2 |
| `SKILL.md`, `assets/control-spec.md`, `references/review-checklist.md` | Cập nhật theo khối xi lanh mới | 2 |
| `assets/FB_Motor.st` | Thêm `FirstScan` để động cơ không tự chạy lại sau mất điện | 3 |
| `references/mitsubishi.md`, `sources.md` | Vùng nhớ giữ khi mất điện của FX3U, cách nối `M8002`, nguồn đối chiếu | 3 |
| `tests/` (mới), `README.md` | Bộ kiểm thử và hướng dẫn chạy | 2, 4 |

`assets/FB_AnalogIn.st` chưa đổi từ bản đầu.

## Điều phải nhớ khi viết tiếp
- Trên FX3U, **bắt buộc** gọi `FB_Motor` và `FB_ClampSeq` với `FirstScan := M8002`, ở mọi vòng quét. Quên nối thì máy có thể tự chạy khi có điện lại.
- `HomeOk` mặc định FALSE nên chưa nối thì không về gốc được. Về gốc sẽ nhả kẹp, vì vậy phải nối với điều kiện an toàn của máy, không gán cứng TRUE.
- Khi lỗi, khối xi lanh tắt cả hai cuộn. Van một cuộn lò xo hồi sẽ tự nhả kẹp; van 5/2 hai cuộn vẫn chạy tiếp tới cuối hành trình.
- Sửa khối `.st` thì chạy lại bộ kiểm thử và sửa bài liên quan. Các bài `[GHI NHẬN]` ghi lại hạn chế đã biết, liệt kê trong README.

## Việc cần làm tiếp

**Người dùng làm trên máy có GX Works2 và PLC**
1. Mở **Tool > Device/Label Automatic-Assign Setting**, ghi lại dải nhãn tự gán. Dải mặc định `M3840-M7679`, `D512-D999` chưa đối chiếu được với tài liệu chính thức (mục 5.8 của SH-080781ENG).
2. Đưa hai khối vào dự án, nối `M8002`, biên dịch và gửi lại lỗi nếu có. Phần `VAR` khai báo trong bảng nhãn, chỉ dán phần thân.
3. Ngắt mạch lực và khóa nguồn khí. Khi ngõ ra đang bật, tắt rồi bật điện PLC, sau đó thử STOP rồi RUN. Ngõ ra phải tắt cho tới khi có lệnh chạy mới.
4. Nếu từng chép skill vào Windows: `git pull`, rồi chạy lại hai lệnh chép trong README. Bản chép không tự cập nhật.

**Claude làm khi có thông tin**
1. Sửa khối theo lỗi biên dịch người dùng gửi, rồi cập nhật mức kiểm tra trong README.
2. Viết chương trình cho máy FX3U của người dùng. Cần người dùng cho biết:
   - mã PLC đầy đủ và phiên bản GX Works2
   - ngôn ngữ muốn dùng (Ladder hay ST)
   - mô tả hoạt động và danh sách I/O
   - cách đấu NO/NC của nút dừng và rơ le quá tải
   - loại van và cảm biến, nếu có xi lanh

**Không gấp:** gộp hai trình mô phỏng `tests/st_scan.py` (chính) và `tests/st_sim.py` (chỉ dùng cho `test_clampseq.py`).

## Bắt đầu phiên sau
Đọc file này, chạy `git pull` và `python tests/run_tests.py`, rồi hỏi người dùng về kết quả GX Works2 hoặc thông tin máy. Đọc `SKILL.md` và `references/mitsubishi.md` trước khi viết code cho FX3U.
