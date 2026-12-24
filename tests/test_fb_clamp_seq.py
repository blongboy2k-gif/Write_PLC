"""FB_ClampSeq: tuần tự xi lanh duỗi, giữ, thu, có timeout."""
import unittest

from st_scan import Sim

IDLE, EXTEND, DWELL, RETRACT, HOMING, FAULT = 0, 10, 20, 30, 40, 900
OUTPUTS = {IDLE: (False, False, False, False), EXTEND: (True, False, True, False),
           DWELL: (True, False, True, False), RETRACT: (False, True, True, False),
           HOMING: (False, True, True, False),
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

    def assertFault(self, c, step, code):
        self.assertStep(c, FAULT)
        self.assertEqual((c.FaultStep, c.FaultCode), (step, code))

    def away(self, **inputs):
        """Đang chờ ở bước 0, xi lanh lưng chừng."""
        return self.home(AtRet=False, **inputs)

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
        """Lỗi 1: mất StopOk ở mọi bước thì tắt cả hai output ngay, ghi đúng bước"""
        for step in (EXTEND, DWELL, RETRACT):
            with self.subTest(step=step):
                c = self.at(step).scan(StopOk=False)
                self.assertFault(c, step, 1)
                self.assertStep(c.run(1000, StopOk=True, StartCmd=False), FAULT)

    def test_extend_timeout(self):
        """Lỗi 2: duỗi quá MoveTime (5 s mặc định)"""
        c = self.at(EXTEND).scan(AtRet=False)  # timer bắt đầu ở đây
        self.assertStep(c.run(4990), EXTEND)
        self.assertFault(c.scan(), EXTEND, 2)

    def test_retract_timeout(self):
        """Lỗi 2: thu quá MoveTime, thời gian duỗi trước đó không tính vào"""
        c = self.at(EXTEND, MoveTime=800).run(700, AtRet=False).scan(AtExt=True)
        c.run(1000).scan()
        self.assertStep(c, RETRACT)
        c.scan(AtExt=False)
        self.assertStep(c.run(790), RETRACT)
        self.assertFault(c.scan(), RETRACT, 2)

    def test_sensor_conflict(self):
        """Lỗi 3: hai cảm biến cùng bật trong lúc chạy, ở mọi bước"""
        for step in (EXTEND, DWELL, RETRACT):
            with self.subTest(step=step):
                c = self.at(step).scan(AtExt=True, AtRet=True)
                self.assertFault(c, step, 3)

    def test_invalid_step(self):
        """Lỗi 5: số bước không hợp lệ thì về trạng thái lỗi"""
        for step in (15, -1, 32767):
            with self.subTest(step=step):
                c = self.home()
                c.state["StepNo"] = step
                self.assertFault(c.scan(), step, 5)

    def test_position_lost_in_dwell(self):
        """Lỗi 6: mất AtExt trong lúc giữ thì dừng ngay"""
        self.assertFault(self.at(DWELL).scan(AtExt=False), DWELL, 6)

    def test_homing_faults(self):
        """Lỗi khi về gốc: mất StopOk, quá thời gian, xung đột cảm biến, mất HomeOk"""
        cases = ((1, dict(StopOk=False), 10), (2, {}, 5010),
                 (3, dict(AtExt=True, AtRet=True), 10), (4, dict(HomeOk=False), 10))
        for code, change, ms in cases:
            with self.subTest(code=code):
                c = self.away(HomeOk=True).scan(HomeCmd=True)
                self.assertStep(c, HOMING)
                self.assertFault(c.run(ms, **change), HOMING, code)

    # --- reset
    def test_reset(self):
        """Reset: về bước 0, xóa mã lỗi, không tự chạy; bấm chạy mới chạy"""
        c = self.at(EXTEND).scan(StopOk=False, StartCmd=False).scan(StopOk=True)
        self.assertStep(c.scan(ResetCmd=True), IDLE)
        self.assertEqual((c.FaultStep, c.FaultCode), (0, 0))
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

    def test_reset_refused_on_conflict(self):
        """Reset: hai cảm biến còn cùng bật thì không reset"""
        c = self.at(EXTEND).scan(AtExt=True).scan(ResetCmd=True)
        self.assertFault(c, EXTEND, 3)

    # --- về gốc
    def test_home_after_fault(self):
        """Về gốc: lỗi khi đang duỗi, reset rồi ra lệnh về gốc, sau đó chạy lại được"""
        c = self.at(DWELL, HomeOk=True).scan(StopOk=False).scan(StopOk=True)
        self.assertStep(c.scan(ResetCmd=True).run(1000), IDLE)
        self.assertStep(c.scan(HomeCmd=True), HOMING)
        self.assertStep(c.run(500, AtExt=False), HOMING)
        self.assertStep(c.scan(AtRet=True), IDLE)
        self.assertFalse(c.Done)
        self.assertStep(c.scan(StartCmd=True), EXTEND)

    def test_home_needs_permission(self):
        """Về gốc: thiếu HomeOk (mặc định) hoặc StopOk thì không chạy, có lại phải bấm lại"""
        for wires, missing in ((dict(), "HomeOk"), (dict(HomeOk=True, StopOk=False), "StopOk")):
            with self.subTest(missing):
                c = self.away(**wires).scan(HomeCmd=True)
                self.assertStep(c, IDLE)
                self.assertStep(c.run(1000, **{missing: True}), IDLE)
                self.assertStep(c.scan(HomeCmd=False).scan(HomeCmd=True), HOMING)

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

    def test_retained_first_scan(self):
        """Khởi động lại, bộ nhớ còn giữ, có nối FirstScan: mọi bước đều về 0, output tắt"""
        for step in (EXTEND, DWELL, RETRACT, FAULT):
            for held in (False, True):
                with self.subTest(step=step, buttons_held=held):
                    c = self.at(EXTEND if step == FAULT else step, HomeOk=True)
                    if step == FAULT:
                        c.scan(StopOk=False).scan(StopOk=True)
                    c.now += 60_000
                    c.scan(FirstScan=True, StartCmd=held, HomeCmd=held, ResetCmd=held)
                    self.assertStep(c, IDLE)
                    self.assertStep(c.run(6000, FirstScan=False), IDLE)
                    self.assertEqual((c.FaultStep, c.FaultCode), (0, 0))

    # --- ghi nhận
    def test_note_retained_without_first_scan(self):
        """[GHI NHẬN] Bộ nhớ còn giữ mà KHÔNG nối FirstScan: có điện lại thì xi lanh chạy tiếp"""
        c = self.at(EXTEND)
        c.now += 1000
        self.assertStep(c.scan(StartCmd=False), EXTEND)
