# Đặc tả điều khiển: <tên máy>

Mục chưa biết ghi `TBD`. Còn `TBD` ở phần dừng, an toàn hoặc I/O thì chưa chạy trên máy thật.

## 1. Đích
| Mục | Giá trị |
|---|---|
| Hãng, mã CPU | |
| Phần mềm, phiên bản | |
| Ngôn ngữ | |
| Mô đun mở rộng, mạng | |

## 2. Quy trình
Mô tả từng bước và điều kiện chuyển bước.

| Bước | Hành động | Chuyển khi | Timeout | Nếu quá thời gian |
|---|---|---|---|---|
| 0 | Chờ | | | |

## 3. I/O
| Tên | Địa chỉ | Kiểu | NO/NC | TRUE nghĩa là | Khi đứt dây/mất điện |
|---|---|---|---|---|---|
| | | | | | |

## 4. Chế độ và dừng
| Sự kiện | Output | Bước hiện tại | Bộ đếm, tham số | Điều kiện chạy lại |
|---|---|---|---|---|
| Dừng thường | | | | |
| Dừng do lỗi | | | | |
| Mạch an toàn tác động | | | | |
| Reset | | | | |
| Về gốc theo lệnh | | | | |
| Có điện lại | | | | |
| Đổi Auto/Manual | | | | |

## 5. Interlock
| Output | Chỉ được bật khi | Tắt ngay khi |
|---|---|---|
| | | |

## 6. Tham số
| Tên | Đơn vị | Mặc định | Min | Max | Lưu khi mất điện |
|---|---|---|---|---|---|
| | | | | | |

## 7. Lỗi
| Mã | Nguyên nhân | Phản ứng | Cách reset |
|---|---|---|---|
| | | | |

## 8. Kiểm thử
| Thao tác | Mong đợi | Kết quả |
|---|---|---|
| Giữ nút chạy khi bật điện | Không chạy | |
| Bấm dừng khi đang chạy | Dừng ngay, nhả ra không tự chạy | |
| Rút dây phản hồi | Báo lỗi đúng thời gian | |
