# Nguồn tham khảo

Nội dung skill này được viết lại, không chép nguyên văn code hay văn bản từ các dự án dưới đây. Xem ngày 2026-12-24.

| Dự án | Giấy phép | Đã tham khảo |
|---|---|---|
| [Arienax/gxworks-agent](https://github.com/Arienax/gxworks-agent) | AGPL-3.0 | Đặc điểm GX Works2/3, nhãn, cảnh báo biên dịch |
| [Maxxis20/tia-portal-skill](https://github.com/Maxxis20/tia-portal-skill) | MIT | Cú pháp SCL, bẫy khi nạp và khởi tạo lại DB |
| [Czarnak/totally-integrated-claude](https://github.com/Czarnak/totally-integrated-claude) | MIT | Tiêu chí rà soát Siemens |
| [ufukefekaya-tr/delta-plc-agent](https://github.com/ufukefekaya-tr/delta-plc-agent) | MIT | Quy tắc sở hữu output, tách các kiểu dừng, phân biệt phần mềm Delta |
| [TechIndustryX/twincat-agent](https://github.com/TechIndustryX/twincat-agent) | PolyForm Noncommercial | Phạm vi chủ đề TwinCAT |
| [Wayan123/multi-plc-agent](https://github.com/Wayan123/multi-plc-agent) | Apache-2.0 (theo GitHub) | Nguyên tắc nạp Omron phải được cho phép |
| [cuiziyang-070509/plc-programming-skill](https://github.com/cuiziyang-070509/plc-programming-skill) | Không thấy | Cách chia quy trình theo bước |
| [alivirgo/Major-AI-Skills](https://github.com/alivirgo/Major-AI-Skills) 2.3.0 | MIT | Rockwell, CODESYS |

## Tài liệu chính thức của hãng

| Tài liệu Mitsubishi | Đã đối chiếu |
|---|---|
| [FXCPU Structured Programming Manual (Device & Common), JY997D26001](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc_fx/jy997d26001/jy997d26001l.pdf) | Vùng giữ `M`, `D` của FX3U |
| [Thông số FX3U-80MT/ES](https://www.mitsubishielectric.com/fa/products/faspec/detail.page?kisyu=%2Fplc_fx&formNm=FX3U-_M-E-_FX3U-80MT%2FES_95&lang=2&category=ex&id=spec) | Vùng giữ `M`, `D` của FX3U |
| [GX Works2 Operating Manual (Structured Project), SH-080781ENG](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080781eng/sh080781engag.pdf) | Nhãn được tự gán thiết bị khi biên dịch, FXCPU không hỗ trợ `VAR_RETAIN` |

Chưa đối chiếu được: dải tự gán mặc định `M3840-M7679`, `D512-D999` (mục 5.8 của SH-080781ENG).

Phần còn lại là kiến thức chung về từng hãng, chưa đối chiếu từng mục với tài liệu chính thức.

## Đã sửa so với nguồn
- Major-AI-Skills ghi watchdog của Logix là Type 01 Code 60. Skill này dùng Type 6 Code 1.
- plc-programming-skill trộn cách đấu NO và NC của nút dừng. Skill này tách rõ.
- Bảng mã lỗi TwinCAT kiểu số 3xxx/4xxx không được đưa vào vì trông giống bản CODESYS/TwinCAT 2; TwinCAT 3 dùng mã `C0xxx`.
