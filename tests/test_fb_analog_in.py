"""FB_AnalogIn: đổi số đếm sang đơn vị kỹ thuật, phát hiện tín hiệu hỏng."""
import unittest

from st_scan import Sim

# 4-20 mA kiểu 0..27648, thang 0..10 bar. Số chỉ để kiểm thử, không phải của mô đun cụ thể.
CONFIG = dict(RawMin=0, RawMax=27648, FaultLow=-2000, FaultHigh=29000,
              EuMin=0.0, EuMax=10.0)


class FbAnalogIn(unittest.TestCase):
    def block(self, raw, **config):
        return Sim("FB_AnalogIn", Raw=raw, **{**CONFIG, **config}).scan()

    def assertGood(self, a, value):
        self.assertEqual((a.Valid, a.ConfigErr), (True, False))
        self.assertAlmostEqual(a.Value, value, places=3)

    # --- trường hợp thường
    def test_scale(self):
        """Thường: đầu thang, giữa thang, cuối thang"""
        for raw, value in ((0, 0.0), (6912, 2.5), (13824, 5.0), (27648, 10.0)):
            with self.subTest(raw=raw):
                self.assertGood(self.block(raw), value)

    def test_offset_scale(self):
        """Thường: RawMin khác 0 và thang có số âm (-50..150)"""
        cfg = dict(RawMin=4000, RawMax=20000, FaultLow=3600, FaultHigh=21000,
                   EuMin=-50.0, EuMax=150.0)
        for raw, value in ((4000, -50.0), (8000, 0.0), (12000, 50.0), (20000, 150.0)):
            with self.subTest(raw=raw):
                self.assertGood(self.block(raw, **cfg), value)

    def test_inverse_scale(self):
        """Thường: thang ngược (EuMin lớn hơn EuMax)"""
        self.assertGood(self.block(6912, EuMin=100.0, EuMax=0.0), 75.0)

    def test_full_int_range(self):
        """Thường: dải -32768..32767 không tràn INT"""
        cfg = dict(RawMin=-32768, RawMax=32767, FaultLow=-32768, FaultHigh=32767)
        for raw, value in ((-32768, 0.0), (0, 5.0), (32767, 10.0)):
            with self.subTest(raw=raw):
                self.assertGood(self.block(raw, **cfg), value)

    # --- lỗi
    def test_limits_inclusive(self):
        """Lỗi: đúng ngưỡng còn hợp lệ, quá một đơn vị là hỏng"""
        for raw, valid in ((-2000, True), (-2001, False), (29000, True), (29001, False)):
            with self.subTest(raw=raw):
                self.assertEqual(self.block(raw).Valid, valid)

    def test_hold_last_good(self):
        """Lỗi: đứt dây hoặc ngắn mạch thì Valid tắt, Value giữ giá trị tốt cuối"""
        for bad in (-32768, 32767):
            with self.subTest(raw=bad):
                a = self.block(13824).scan(5, Raw=bad)
                self.assertFalse(a.Valid)
                self.assertAlmostEqual(a.Value, 5.0, places=3)

    def test_config_error(self):
        """Lỗi: RawMax bằng hoặc nhỏ hơn RawMin thì báo ConfigErr, không chia cho 0"""
        for raw_max in (0, -1):
            with self.subTest(RawMax=raw_max):
                a = self.block(0, RawMax=raw_max)
                self.assertEqual((a.Valid, a.ConfigErr, a.Value), (False, True, 0.0))

    # --- reset (khối không có đầu vào reset: tự hồi phục)
    def test_recover(self):
        """Reset: khối không có nút reset, tín hiệu tốt lại thì tự hợp lệ ngay"""
        self.assertGood(self.block(0).scan(Raw=32767).scan(Raw=27648), 10.0)

    def test_recover_config(self):
        """Reset: sửa đúng cấu hình thì ConfigErr tự xóa"""
        self.assertGood(self.block(13824, RawMax=0).scan(RawMax=27648), 5.0)

    # --- khởi động lại
    def test_restart_good(self):
        """Khởi động lại nguội, tín hiệu tốt: có giá trị đúng ngay vòng quét đầu"""
        a = self.block(13824)
        a.restart()
        self.assertGood(a.scan(), 5.0)

    def test_restart_bad(self):
        """Khởi động lại nguội khi đứt dây: Valid tắt, Value về 0 (mất giá trị tốt cuối)"""
        a = self.block(13824).scan(Raw=-32768)
        a.restart()
        a.scan()
        self.assertEqual((a.Valid, a.Value), (False, 0.0))

    # --- ghi nhận
    def test_note_no_clamp(self):
        """[GHI NHẬN] Ngoài RawMin..RawMax nhưng chưa tới ngưỡng hỏng: Value vượt thang"""
        self.assertGood(self.block(-1000), -0.3617)
        self.assertGood(self.block(29000), 10.489)

    def test_note_fault_limits_unchecked(self):
        """[GHI NHẬN] Đặt ngược FaultLow/FaultHigh: Valid luôn tắt nhưng không báo ConfigErr"""
        a = self.block(13824, FaultLow=29000, FaultHigh=-2000)
        self.assertEqual((a.Valid, a.ConfigErr), (False, False))
