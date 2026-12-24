"""FB_Motor: động cơ có phản hồi, quá tải và chốt lỗi."""
import unittest

from st_scan import Sim

HEALTHY = dict(StopOk=True, Permissive=True, OverloadOk=True)


class FbMotor(unittest.TestCase):
    def ready(self, **inputs):
        """Đã có điện, mọi điều kiện tốt, đang dừng."""
        return Sim("FB_Motor", **{**HEALTHY, **inputs}).scan()

    def running(self, **inputs):
        m = self.ready(**inputs).scan(StartCmd=True).scan(StartCmd=False, RunFb=True)
        self.assertTrue(m.Running)
        return m

    def assertFault(self, m, code):
        self.assertEqual((m.RunOut, m.Running, m.Fault, m.FaultCode),
                         (False, False, True, code))

    def assertStopped(self, m):
        self.assertEqual((m.RunOut, m.Running, m.Fault, m.FaultCode),
                         (False, False, False, 0))

    # --- trường hợp thường
    def test_start_and_hold(self):
        """Thường: bấm chạy thì chạy, nhả nút vẫn giữ"""
        m = self.ready().scan(StartCmd=True)
        self.assertTrue(m.RunOut)
        self.assertFalse(m.Running, "chưa có phản hồi thì chưa báo đang chạy")
        m.scan(StartCmd=False, RunFb=True).run(60_000)
        self.assertTrue(m.RunOut and m.Running)
        self.assertFalse(m.Fault)

    def test_stop_same_scan(self):
        """Thường: bấm dừng thì tắt ngay trong vòng quét đó, nhả ra không tự chạy"""
        m = self.running().scan(StopOk=False)
        self.assertFalse(m.RunOut)
        m.scan(RunFb=False).run(5000, StopOk=True)
        self.assertStopped(m)

    def test_stop_beats_start(self):
        """Thường: bấm chạy và dừng cùng lúc thì dừng thắng"""
        self.assertStopped(self.ready().scan(StartCmd=True, StopOk=False))

    def test_start_held_through_stop(self):
        """Thường: giữ nút chạy lúc nhả dừng thì không chạy, bấm lại mới chạy"""
        m = self.ready().scan(StopOk=False, StartCmd=True).run(1000, StopOk=True)
        self.assertStopped(m)
        self.assertTrue(m.scan(StartCmd=False).scan(StartCmd=True).RunOut)

    def test_permissive(self):
        """Thường: mất điều kiện cho phép thì dừng, có lại không tự chạy"""
        m = self.running().scan(Permissive=False)
        self.assertFalse(m.RunOut)
        m.scan(RunFb=False).run(1000, Permissive=True)
        self.assertStopped(m)
        self.assertStopped(m.scan(StartCmd=True, Permissive=False))

    # --- lỗi
    def test_overload(self):
        """Lỗi 1: quá tải thì tắt ngay và chốt lỗi, kể cả khi rơ le đã hồi"""
        m = self.running().scan(OverloadOk=False)
        self.assertFault(m, 1)
        m.scan(RunFb=False).run(5000, OverloadOk=True)
        self.assertFault(m, 1)

    def test_no_feedback(self):
        """Lỗi 2: không có phản hồi, báo đúng sau FbTime (2 s mặc định)"""
        m = self.ready().scan(StartCmd=True).scan(StartCmd=False)  # timer bắt đầu ở đây
        m.run(1990)
        self.assertTrue(m.RunOut)
        self.assertFalse(m.Fault)
        self.assertFault(m.scan(), 2)

    def test_feedback_lost_while_running(self):
        """Lỗi 2: mất phản hồi khi đang chạy; mất thoáng qua thì không báo"""
        m = self.running().run(1500, RunFb=False).scan(RunFb=True).run(1500, RunFb=False)
        self.assertFalse(m.Fault, "timer phải đếm lại từ đầu")
        self.assertFault(m.run(600), 2)

    def test_welded_contactor(self):
        """Lỗi 3: còn phản hồi sau khi dừng quá FbTime (công tắc tơ dính)"""
        m = self.running().scan(StopOk=False)  # timer nhìn lệnh của vòng quét trước
        m.scan().run(1990)
        self.assertFalse(m.Fault)
        self.assertFault(m.scan(), 3)

    def test_custom_feedback_time(self):
        """Lỗi 2: FbTime đặt khác mặc định thì có tác dụng"""
        m = self.ready(FbTime=500).scan(StartCmd=True).scan()
        self.assertFalse(m.run(490).Fault)
        self.assertFault(m.scan(), 2)

    def test_first_fault_wins(self):
        """Lỗi: giữ mã lỗi đầu tiên khi có thêm lỗi khác"""
        m = self.running().scan(OverloadOk=False).run(5000)  # phản hồi dính thêm vào
        self.assertFault(m, 1)

    def test_start_ignored_in_fault(self):
        """Lỗi: đang lỗi thì bấm chạy không có tác dụng"""
        m = self.ready().scan(OverloadOk=False).scan(OverloadOk=True)
        self.assertFault(m.scan(StartCmd=True), 1)

    # --- reset
    def test_reset_only_clears(self):
        """Reset: chỉ xóa lỗi, không chạy lại; bấm chạy mới chạy"""
        m = self.running().scan(OverloadOk=False, RunFb=False).scan(OverloadOk=True)
        m.scan(ResetCmd=True)
        self.assertStopped(m)
        m.run(1000, ResetCmd=False)
        self.assertStopped(m)
        self.assertTrue(m.scan(StartCmd=True).RunOut)

    def test_reset_with_start_held(self):
        """Reset: đang giữ nút chạy thì reset xong vẫn đứng yên"""
        m = self.ready().scan(OverloadOk=False, StartCmd=True).scan(OverloadOk=True)
        self.assertStopped(m.scan(ResetCmd=True).run(1000))

    def test_reset_cause_present(self):
        """Reset: nguyên nhân còn thì lỗi chốt lại ngay (quá tải, công tắc tơ dính)"""
        m = self.ready().scan(OverloadOk=False)
        self.assertFault(m.scan(ResetCmd=True), 1)
        m = self.ready().run(2100, RunFb=True)
        self.assertFault(m, 3)
        self.assertFault(m.scan(ResetCmd=True), 3)

    def test_reset_held_does_not_mask(self):
        """Reset: giữ nút reset không che được lỗi mới"""
        m = self.running().scan(ResetCmd=True).scan(OverloadOk=False).scan(OverloadOk=True)
        self.assertFault(m.run(1000), 1)

    # --- khởi động lại
    def test_power_up(self):
        """Khởi động lại: giữ nút chạy khi có điện thì không chạy, nhả rồi bấm mới chạy"""
        m = Sim("FB_Motor", StartCmd=True, **HEALTHY).run(1000)
        self.assertStopped(m)
        self.assertTrue(m.scan(StartCmd=False).scan(StartCmd=True).RunOut)

    def test_restart_while_running(self):
        """Khởi động lại nguội khi đang chạy: đứng yên, chờ lệnh mới"""
        m = self.running()
        m.restart()
        m.run(1000, RunFb=False)
        self.assertStopped(m)
        self.assertTrue(m.scan(StartCmd=True).RunOut)

    def test_restart_overload_present(self):
        """Khởi động lại nguội khi còn quá tải: báo lỗi 1 ngay vòng quét đầu"""
        m = self.ready().scan(OverloadOk=False)
        m.restart()
        self.assertFault(m.scan(), 1)

    def power_cycle(self, m, **first_scan):
        """Mất điện một phút, mọi biến giữ nguyên (RETAIN, hoặc nhãn tự gán trên FX3U)."""
        m.now += 60_000
        return m.scan(RunFb=False, **first_scan)

    def test_retained_first_scan(self):
        """Khởi động lại, bộ nhớ còn giữ, có nối FirstScan: đứng yên, xóa lỗi cũ, chờ lệnh mới"""
        faulted = self.running().scan(OverloadOk=False).scan(OverloadOk=True)
        for m in (self.running(), faulted):
            for held in (False, True):
                with self.subTest(fault=m.Fault, start_held=held):
                    self.assertStopped(self.power_cycle(m, FirstScan=True, StartCmd=held))
                    self.assertStopped(m.run(5000, FirstScan=False))
                    self.assertTrue(m.scan(StartCmd=False).scan(StartCmd=True).RunOut)

    def test_first_scan_overload(self):
        """Khởi động lại với FirstScan khi còn quá tải: báo lỗi 1 ngay"""
        self.assertFault(self.power_cycle(self.running(), FirstScan=True, OverloadOk=False), 1)

    # --- ghi nhận: hành vi hiện tại, người dùng khối cần biết
    def test_note_retained_without_first_scan(self):
        """[GHI NHẬN] Bộ nhớ còn giữ mà KHÔNG nối FirstScan: có điện lại thì tự chạy lại"""
        self.assertTrue(self.power_cycle(self.running()).RunOut)

    def test_note_start_with_stuck_feedback(self):
        """[GHI NHẬN] Phản hồi dính nhưng bấm chạy trước FbTime: vẫn chạy, không báo lỗi 3"""
        m = self.running().scan(StopOk=False).run(1000, StopOk=True)  # RunFb vẫn TRUE
        m.scan(StartCmd=True)
        self.assertTrue(m.RunOut and m.Running)
        self.assertFalse(m.run(10_000).Fault)
