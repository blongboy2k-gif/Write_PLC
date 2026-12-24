"""FB_ClampSeq: tuần tự xi lanh duỗi, giữ, thu, có timeout."""
import unittest

from st_scan import Sim

IDLE, EXTEND, DWELL, RETRACT, FAULT = 0, 10, 20, 30, 900
OUTPUTS = {IDLE: (False, False, False, False), EXTEND: (True, False, True, False),
           DWELL: (True, False, True, False), RETRACT: (False, True, True, False),
           FAULT: (False, False, False, True)}


class FbClampSeq(unittest.TestCase):
    def assertStep(self, c, step):
        """Đúng bước, và output đúng với bước đó."""
        self.assertEqual(c.StepNo, step)
        self.assertEqual((c.ExtendOut, c.RetractOut, c.Busy, c.Fault), OUTPUTS[step])

    def home(self, **inputs):
        """Đã có điện, xi lanh ở vị trí thu, đang chờ."""
        c = Sim("FB_ClampSeq", **{"StopOk": True, "AtRet": True, **inputs}).scan()
        self.assertStep(c, IDLE)
        return c

    def at(self, step, **inputs):
        """Đưa khối tới đúng bước bằng tín hiệu bình thường."""
        c = self.home(**inputs).scan(StartCmd=True)
        if step != EXTEND:
            c.scan(StartCmd=False, AtRet=False).run(500).scan(AtExt=True)
        if step == RETRACT:
            c.run(c.DwellTime).scan()
        self.assertStep(c, step)
        return c

    # --- trường hợp thường
    def test_full_cycle_twice(self):
        """Thường: hai chu trình liền nhau, Done bật đúng một vòng quét mỗi lần"""
        c = self.home()
        for _ in range(2):
            self.assertStep(c.scan(StartCmd=True), EXTEND)
            self.assertStep(c.run(1000, StartCmd=False, AtRet=False), EXTEND)
            self.assertStep(c.scan(AtExt=True), DWELL)
            self.assertStep(c.run(1000), DWELL)
            self.assertStep(c.scan(), RETRACT)
            self.assertStep(c.run(1000, AtExt=False), RETRACT)
            self.assertFalse(c.Done)
            self.assertStep(c.scan(AtRet=True), IDLE)
            self.assertTrue(c.Done)
            self.assertFalse(c.scan().Done)

    def test_start_held_one_cycle(self):
        """Thường: giữ nút chạy chỉ được một chu trình"""
        c = self.home().scan(StartCmd=True).scan(AtRet=False).scan(AtExt=True)
        c.run(1100).scan(AtExt=False).scan(AtRet=True)
        self.assertTrue(c.Done)
        self.assertStep(c.run(3000), IDLE)

    def test_start_conditions(self):
        """Thường: không chạy khi mất StopOk, chưa ở vị trí thu, hoặc hai cảm biến cùng bật"""
        for bad in (dict(StopOk=False), dict(AtRet=False), dict(AtExt=True)):
            with self.subTest(**bad):
                self.assertStep(self.home(**bad).scan(StartCmd=True), IDLE)

    def test_start_held_through_stop(self):
        """Thường: giữ nút chạy lúc StopOk có lại thì không chạy"""
        c = self.home(StopOk=False).scan(StartCmd=True).run(1000, StopOk=True)
        self.assertStep(c, IDLE)

    def test_dwell_time(self):
        """Thường: DwellTime đặt 300 ms và 0 ms đều đúng"""
        c = self.at(DWELL, DwellTime=300)
        self.assertStep(c.run(300), DWELL)
        self.assertStep(c.scan(), RETRACT)
        self.assertStep(self.at(DWELL, DwellTime=0).scan(), RETRACT)

    # --- lỗi
    def test_stop_every_step(self):
        """Lỗi: mất StopOk ở mọi bước thì tắt cả hai output ngay, ghi đúng bước"""
        for step in (EXTEND, DWELL, RETRACT):
            with self.subTest(step=step):
                c = self.at(step).scan(StopOk=False)
                self.assertStep(c, FAULT)
                self.assertEqual(c.FaultStep, step)
                self.assertStep(c.run(1000, StopOk=True, StartCmd=False), FAULT)

    def test_extend_timeout(self):
        """Lỗi: duỗi quá MoveTime (5 s mặc định)"""
        c = self.at(EXTEND).scan(AtRet=False)  # timer bắt đầu ở đây
        self.assertStep(c.run(4990), EXTEND)
        self.assertStep(c.scan(), FAULT)
        self.assertEqual(c.FaultStep, EXTEND)

    def test_retract_timeout(self):
        """Lỗi: thu quá MoveTime, thời gian duỗi trước đó không tính vào"""
        c = self.at(EXTEND, MoveTime=800).run(700, AtRet=False).scan(AtExt=True)
        c.run(1000).scan()
        self.assertStep(c, RETRACT)
        c.scan(AtExt=False)
        self.assertStep(c.run(790), RETRACT)
        self.assertStep(c.scan(), FAULT)
        self.assertEqual(c.FaultStep, RETRACT)

    def test_sensor_conflict(self):
        """Lỗi: hai cảm biến cùng bật trong lúc chạy, ở mọi bước"""
        for step in (EXTEND, DWELL, RETRACT):
            with self.subTest(step=step):
                c = self.at(step).scan(AtExt=True, AtRet=True)
                self.assertStep(c, FAULT)
                self.assertEqual(c.FaultStep, step)

    def test_invalid_step(self):
        """Lỗi: số bước không hợp lệ thì về trạng thái lỗi"""
        for step in (15, -1, 32767):
            with self.subTest(step=step):
                c = self.home()
                c.state["StepNo"] = step
                self.assertStep(c.scan(), FAULT)
                self.assertEqual(c.FaultStep, step)

    # --- reset
    def test_reset(self):
        """Reset: về bước 0, xóa FaultStep, không tự chạy; bấm chạy mới chạy"""
        c = self.at(EXTEND).scan(StopOk=False, StartCmd=False).scan(StopOk=True)
        self.assertStep(c.scan(ResetCmd=True), IDLE)
        self.assertEqual(c.FaultStep, 0)
        self.assertStep(c.run(1000, ResetCmd=False), IDLE)
        self.assertStep(c.scan(StartCmd=True), EXTEND)

    def test_reset_needs_stop_ok(self):
        """Reset: chưa có StopOk thì không reset; giữ nút rồi có StopOk cũng không"""
        c = self.at(EXTEND).scan(StopOk=False).scan(ResetCmd=True)
        self.assertStep(c, FAULT)
        self.assertStep(c.run(500, StopOk=True), FAULT)
        self.assertStep(c.scan(ResetCmd=False).scan(ResetCmd=True), IDLE)

    def test_reset_with_start_held(self):
        """Reset: đang giữ nút chạy thì reset xong vẫn đứng yên"""
        c = self.at(EXTEND).scan(StopOk=False).scan(StopOk=True).scan(ResetCmd=True)
        self.assertStep(c.run(1000), IDLE)

    def test_reset_mid_cycle_ignored(self):
        """Reset: bấm reset khi đang chạy bình thường không ảnh hưởng"""
        self.assertStep(self.at(DWELL).scan(ResetCmd=True), DWELL)

    # --- khởi động lại
    def test_power_up(self):
        """Khởi động lại: giữ nút chạy khi có điện thì không chạy, nhả rồi bấm mới chạy"""
        c = Sim("FB_ClampSeq", StopOk=True, AtRet=True, StartCmd=True).run(1000)
        self.assertStep(c, IDLE)
        self.assertStep(c.scan(StartCmd=False).scan(StartCmd=True), EXTEND)

    def test_restart_every_step(self):
        """Khởi động lại nguội ở mọi bước: về bước 0, hai output tắt"""
        for step in (EXTEND, DWELL, RETRACT):
            with self.subTest(step=step):
                c = self.at(step)
                c.restart()
                self.assertStep(c.run(1000), IDLE)

    # --- ghi nhận
    def test_note_no_way_home(self):
        """[GHI NHẬN] Lỗi khi xi lanh đang duỗi: reset xong khối không thu về được"""
        c = self.at(DWELL).scan(StopOk=False).scan(StopOk=True).scan(ResetCmd=True)
        self.assertStep(c, IDLE)
        self.assertStep(c.scan(StartCmd=True).run(1000), IDLE)
        self.assertFalse(c.RetractOut)

    def test_note_position_lost_in_dwell(self):
        """[GHI NHẬN] Mất AtExt trong lúc giữ: không báo lỗi, vẫn đếm giờ và chạy tiếp"""
        c = self.at(DWELL).scan(AtExt=False)
        self.assertStep(c, DWELL)
        self.assertStep(c.run(1000), RETRACT)

    def test_note_cause_not_reported(self):
        """[GHI NHẬN] Dừng, timeout và xung đột cảm biến cho cùng FaultStep, không rõ nguyên nhân"""
        stop = self.at(EXTEND).scan(StopOk=False)
        timeout = self.at(EXTEND).run(6000, AtRet=False)
        conflict = self.at(EXTEND).scan(AtExt=True)
        for c in (stop, timeout, conflict):
            self.assertStep(c, FAULT)
            self.assertEqual(c.FaultStep, EXTEND)
