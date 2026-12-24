# Write_PLC

Dự án PLC và skill **WritePLC** cho Claude Code.

## Dùng
Mở Claude Code trong thư mục repo này, rồi yêu cầu bình thường hoặc gõ `/write-plc`. Ví dụ:

> Viết ladder cho FX5U: băng tải chạy bằng X0, dừng bằng X1 (NC), quá tải X2 (NC), output Y0.

## Dùng cho mọi dự án (Windows)
Chạy trong thư mục repo này:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force .claude\skills\write-plc "$HOME\.claude\skills\"
```

Mở lại Claude Code sau khi chép.

## Nội dung
- `.claude/skills/write-plc/SKILL.md`: quy trình và quy tắc chung.
- `references/`: ghi chú theo hãng, danh sách rà soát, nguồn tham khảo.
- `assets/`: ba khối ST mẫu và mẫu đặc tả điều khiển.
- `tests/`: bộ kiểm thử cho ba khối ST mẫu.

## Kiểm thử
Cần Python 3.8 trở lên, không phải cài thêm gì. Chạy trong thư mục repo này:

```
python tests/run_tests.py
```

Lệnh in từng bài `ĐẠT` hoặc `HỎNG`, dòng `KẾT QUẢ` ở cuối, và trả mã thoát 0 khi tất cả đạt. Bộ kiểm thử đọc thẳng các file `.st` trong `assets/`, nên sửa khối là chạy lại được ngay. `test_clampseq.py` mô phỏng thêm `FB_ClampSeq` cùng xi lanh và ba loại van. Mỗi khối có các bài cho trường hợp thường, lỗi, reset và khởi động lại nguội. `FB_AnalogIn` không có đầu vào reset nên phần đó kiểm tra việc tự hồi phục.

### Hành vi cần biết trước khi dùng
Các bài có nhãn `[GHI NHẬN]` ghi lại hành vi hiện tại mà người dùng khối cần tự xử lý. Đây không phải hành vi được khuyến nghị; nếu sau này sửa khối thì sửa cả bài tương ứng.

| Khối | Hành vi hiện tại |
|---|---|
| `FB_Motor`, `FB_ClampSeq` | Bộ nhớ còn giữ khi mất điện (RETAIN, hoặc nhãn tự gán trên FX3U) mà không nối `FirstScan`: có điện lại thì động cơ hoặc xi lanh tự chạy tiếp. Trên FX3U phải nối `FirstScan := M8002`. |
| `FB_Motor` | Công tắc tơ dính nhưng bấm chạy lại trước khi hết `FbTime`: khối vẫn chạy, chưa báo lỗi 3. |
| `FB_AnalogIn` | Tín hiệu ngoài `RawMin..RawMax` nhưng chưa tới ngưỡng hỏng: `Value` vượt ra ngoài thang, không bị chặn. |
| `FB_AnalogIn` | Đặt ngược `FaultLow` và `FaultHigh`: `Valid` luôn tắt nhưng không báo `ConfigErr`. |

## Mức kiểm tra
Ba khối ST đã được mô phỏng từng vòng quét bằng bộ kiểm thử trên. **Chưa biên dịch trong phần mềm của hãng nào và chưa chạy trên PLC thật.** Mô phỏng không thay cho hai bước đó:

- Trình mô phỏng (`tests/st_scan.py`, và `tests/st_sim.py` cho `test_clampseq.py`) tự viết, chỉ hiểu phần ST mà ba khối đang dùng. Nó không cho biết code có biên dịch được trong TIA Portal, GX Works, TwinCAT hay phần mềm khác không.
- `TON` và `R_TRIG` theo IEC 61131-3. Chi tiết của từng hãng có thể khác.
- Vòng quét giả lập đều 10 ms. Chưa kiểm tra vòng quét dao động, thời gian lọc input, nhiễu, van, xi lanh hay công tắc tơ thật.
- Khởi động lại nguội được mô phỏng bằng cách đưa mọi biến về giá trị đầu. Vùng nhớ lưu trữ trên PLC thật tùy cấu hình.
- Kiểm thử đạt không chứng minh máy an toàn. Vẫn phải biên dịch, chạy thử không tải và nghiệm thu tại máy.
