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
- `tests/`: mô phỏng `FB_ClampSeq` với ba loại van, chỉ cần Python 3:

```
python3 -m unittest discover -s tests -v
```

## Mức kiểm tra
Ba khối ST đã qua kiểm tra cú pháp và mô phỏng từng vòng quét bằng công cụ trên máy tính. Chưa biên dịch trong phần mềm của hãng nào và chưa chạy trên PLC thật.
