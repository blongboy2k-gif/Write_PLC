# FB_ClampSeq: lỗi, về gốc, van và cảm biến

Đọc khi dùng hoặc chuyển đổi [FB_ClampSeq.st](../assets/FB_ClampSeq.st).

## Mã lỗi
`FaultCode` cho biết nguyên nhân, `FaultStep` cho biết bước. Chỉ nguyên nhân đầu tiên được giữ, tới khi reset.

| Mã | Nguyên nhân | Kiểm tra trước khi reset |
|---|---|---|
| 0 | Không lỗi | |
| 1 | Mất `StopOk` (dừng thường hoặc mạch dừng) | Đã cho phép chạy lại chưa |
| 2 | Quá `MoveTime` ở bước 10, 30 hoặc 40 | Kẹt, thiếu khí, van, **hoặc cảm biến cuối hành trình không lên** |
| 3 | `AtExt` và `AtRet` cùng bật | Cảm biến dính, lệch, chập dây |
| 4 | Mất `HomeOk` khi đang về gốc | Vùng chuyển động, chi tiết đang kẹp |
| 5 | Số bước không hợp lệ | Chỗ khác ghi đè `StepNo`, lỗi chương trình |
| 6 | Mất `AtExt` khi đang giữ kẹp (bước 20) | Kẹp trượt, tụt áp, cảm biến lỏng hoặc đứt dây |

- `Fault` bật cả khi dừng thường (mã 1), như trước đây. HMI dùng mã để phân biệt.
- Cảm biến đứt dây khi xi lanh đang chạy báo mã 2, không phải mã 3, vì khối chỉ thấy tín hiệu không lên. `AtExt` đứt dây khi đang giữ kẹp báo mã 6.
- Mã 6 tác động ngay trong một vòng quét, không có thời gian trễ. Như mọi lỗi khác, nó tắt `ExtendOut`: với van một cuộn lò xo hồi, **kẹp sẽ nhả**. Cảm biến chập chờn thì lọc ở input.

## Phục hồi
1. Xử lý nguyên nhân. Reset bị từ chối khi `StopOk` còn mất hoặc hai cảm biến còn cùng bật.
2. Cạnh lên `ResetCmd`: về bước 0, xóa mã, **không có chuyển động do khối ra lệnh**.
3. Cạnh lên `HomeCmd` khi `StopOk` và `HomeOk` đều TRUE: bước 40, `RetractOut` bật tới khi `AtRet`.
4. Cạnh lên `StartCmd` để chạy chu trình mới. Về gốc không phát `Done`.

## Có điện lại
Nối `FirstScan` với bit vòng quét đầu của PLC. Trên FX3U là **bắt buộc**: `FirstScan := M8002`, vì nhãn tự gán có thể nằm trong vùng giữ khi mất điện. Quên nối thì khối có thể tiếp tục bước cũ và xi lanh tự chạy khi có điện. Phải gọi khối ở mọi vòng quét, kể cả vòng đầu.

Có điện lại khi xi lanh đang lưng chừng thì ra lệnh về gốc như mục 3 ở trên.

## Điều kiện về gốc
Lệnh về gốc bị chặn không được nhớ: đủ điều kiện rồi vẫn phải bấm lại.

`HomeOk` là điều kiện cho phép của máy: không có người trong vùng chuyển động, và chi tiết được đỡ vì **về gốc sẽ nhả kẹp**. Mặc định FALSE nên chưa nối thì không về gốc được. Đừng gán cứng TRUE. Muốn kiểu giữ nút mới chạy thì gán `HomeOk := <điều kiện máy> AND <nút về gốc>`; nhả nút sẽ dừng với mã 4.

`StopOk` và `HomeOk` chỉ là logic chương trình thường, không thay cho mạch an toàn.

## Giả định về van
Khối tắt cả hai cuộn khi lỗi. Xi lanh phản ứng tùy loại van:

| Van | Khi tắt cả hai cuộn giữa hành trình | Lưu ý |
|---|---|---|
| 5/3 giữa đóng | Dừng và giữ gần vị trí đó, có thể trôi do rò khí | Hợp nhất với khối này |
| 5/2 hai cuộn | **Chạy tiếp** tới cuối hành trình theo hướng cuối | Tắt cuộn không dừng được chuyển động |
| 5/2 một cuộn, lò xo hồi | **Tự lùi về và nhả kẹp ngay**, không cần `HomeCmd` hay `HomeOk` | Chỉ nối `ExtendOut`; `HomeOk` không chặn được chuyển động này |

Chưa xét van 5/3 giữa xả hoặc giữa cấp khí, tải thẳng đứng, và mạch xả khí khi dừng khẩn.

## Giả định về cảm biến
- Hai cảm biến cuối hành trình riêng, TRUE là xi lanh đang ở vị trí đó. Lưng chừng thì cả hai FALSE.
- Tín hiệu đã lọc dội ở input và rộng hơn một vòng quét.
- `AtExt` giữ TRUE liên tục trong lúc kẹp.
- `StopOk` đấu NC: đứt dây thì dừng.
- `MoveTime` dài hơn thời gian đi hết hành trình lúc bình thường.
