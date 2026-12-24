"""Mô phỏng FB_ClampSeq cùng xi lanh và van. Chạy: python3 -m unittest discover -s tests -v"""
import os
import unittest

from st_sim import Block

ST = os.environ.get("CLAMPSEQ_ST") or os.path.join(
    os.path.dirname(__file__), "..", ".claude/skills/write-plc/assets/FB_ClampSeq.st")
SCAN = 10          # ms
STROKE = 500       # ms cho hết hành trình
VALVES = ("5/2 hai cuộn", "5/2 một cuộn lò xo hồi", "5/3 giữa đóng")


class Rig:
    """Khối ST nối với xi lanh. pos: 0 = gốc, STROKE = hết hành trình."""

    def __init__(self, valve, pos=0, **inputs):
        self.valve, self.pos, self.now = valve, pos, 0
        self.spool = -1                      # hướng van đang đẩy: -1 lùi, 0 giữ, 1 tiến
        self.jam = False                     # kẹt cơ khí
        self.force = {}                      # cảm biến bị ép giá trị, ví dụ đứt dây
        self.inp = dict(StartCmd=False, StopOk=True, ResetCmd=False, HomeCmd=False, HomeOk=True)
        self.inp.update(inputs)
        self.fb = Block(ST)
        self.done = 0

    def __getattr__(self, name):
        return self.fb.v[name]

    def scan(self, n=1):
        for _ in range(n):
            self.now += SCAN
            sensors = {"AtRet": self.pos <= 0, "AtExt": self.pos >= STROKE, **self.force}
            self.fb.scan(self.now, **sensors, **self.inp)
            assert not (self.ExtendOut and self.RetractOut), "hai cuộn cùng bật"
            self.done += self.Done
            if self.ExtendOut:
                self.spool = 1
            elif self.RetractOut or "một cuộn" in self.valve:
                self.spool = -1
            elif "5/3" in self.valve:
                self.spool = 0
            if not self.jam:
                self.pos = max(0, min(STROKE, self.pos + self.spool * SCAN))

    def pulse(self, name):
        self.inp[name] = True
        self.scan(2)
        self.inp[name] = False
        self.scan(2)

    def until(self, cond, limit=1000):
        for _ in range(limit):
            if cond():
                return
            self.scan()
        raise AssertionError(f"không đạt điều kiện, StepNo={self.StepNo}, pos={self.pos}")

    def go_to(self, step):
        """Đưa khối tới giữa bước cần thử."""
        self.scan(2)
        if step == 40:
            self.pos = STROKE // 2
            self.spool = 0 if "5/3" in self.valve else -1
            self.scan()
            self.pulse("HomeCmd")
        else:
            self.pulse("StartCmd")
        self.until(lambda: self.StepNo == step)
        self.scan(5)
        assert self.StepNo == step


def fail_stop(r):
    r.inp["StopOk"] = False
    return 1, lambda: r.inp.update(StopOk=True)


def fail_timeout(r):
    r.jam = True
    return 2, lambda: setattr(r, "jam", False)


def fail_sensors(r):
    r.force = {"AtExt": True, "AtRet": True}
    return 3, lambda: setattr(r, "force", {})


def fail_home_ok(r):
    r.inp["HomeOk"] = False
    return 4, lambda: r.inp.update(HomeOk=True)


def fail_lost_ext(r):
    r.force = {"AtExt": False}
    return 6, lambda: setattr(r, "force", {})


def fail_bad_step(r):
    r.fb.v["StepNo"] = 55
    return 5, lambda: None


class Recovery(unittest.TestCase):
    def recover(self, valve, step, fail):
        r = Rig(valve)
        r.go_to(step)
        code, repair = fail(r)
        r.until(lambda: r.Fault)
        self.assertEqual(r.FaultCode, code)
        self.assertEqual(r.FaultStep, 55 if fail is fail_bad_step else step)
        r.scan(5)
        self.assertFalse(r.ExtendOut or r.RetractOut)
        self.assertEqual(r.FaultCode, code)          # vẫn giữ nguyên nhân đầu tiên
        repair()
        r.pulse("ResetCmd")
        r.scan(200)                                  # reset không được tự gây chuyển động
        self.assertEqual((r.StepNo, r.FaultCode, r.FaultStep), (0, 0, 0))
        self.assertFalse(r.ExtendOut or r.RetractOut)
        away = r.pos > 0
        if away:
            r.pulse("StartCmd")
            self.assertEqual(r.StepNo, 0)            # chưa ở gốc thì không chạy chu trình
            r.pulse("HomeCmd")
            self.assertEqual(r.StepNo, 40)
            r.until(lambda: r.StepNo == 0)
        self.assertEqual(r.pos, 0)
        self.assertEqual(r.done, 0)                  # về gốc không tính là xong chu trình
        r.pulse("StartCmd")
        r.until(lambda: r.done == 1)
        self.assertEqual(r.pos, 0)
        return away

    def test_every_step_every_cause_every_valve(self):
        homed = 0
        for valve in VALVES:
            for step in (10, 20, 30, 40):
                causes = [fail_stop, fail_sensors, fail_bad_step]
                # bước 20 chỉ chờ thời gian giữ nên không có timeout
                causes.append(fail_lost_ext if step == 20 else fail_timeout)
                if step == 40:
                    causes.append(fail_home_ok)
                for fail in causes:
                    with self.subTest(valve=valve, step=step, cause=fail.__name__):
                        homed += self.recover(valve, step, fail)
        self.assertGreater(homed, 0)

    def test_power_up_mid_stroke(self):
        r = Rig("5/3 giữa đóng", pos=STROKE // 2)
        r.spool = 0
        r.scan(5)
        r.pulse("HomeCmd")
        r.until(lambda: r.StepNo == 0)
        self.assertEqual(r.pos, 0)


class PowerCycle(unittest.TestCase):
    """Có điện lại mà mọi biến, kể cả InitDone và timer, còn nguyên như trên FX3U."""

    def restart(self, step, buttons=False):
        r = Rig("5/3 giữa đóng")
        if step == 0:
            r.scan(3)
        elif step == 900:
            r.go_to(10)
            r.inp["StopOk"] = False
            r.scan(2)
            r.inp["StopOk"] = True
        else:
            r.go_to(step)
        r.now += 60000                           # mất điện 1 phút
        r.spool, pos = 0, r.pos
        r.inp.update(FirstScan=True, StartCmd=buttons, HomeCmd=buttons, ResetCmd=buttons)
        r.scan()
        r.inp["FirstScan"] = False
        self.assertFalse(r.ExtendOut or r.RetractOut)
        r.scan(1000)
        self.assertEqual((r.StepNo, r.FaultCode, r.FaultStep, r.pos), (0, 0, 0, pos))
        return r

    def test_retained_state_every_step(self):
        for step in (0, 10, 20, 30, 40, 900):
            for buttons in (False, True):
                with self.subTest(step=step, buttons=buttons):
                    r = self.restart(step, buttons)
                    r.inp.update(StartCmd=False, HomeCmd=False, ResetCmd=False)
                    r.scan(2)
                    if r.pos > 0:
                        r.pulse("HomeCmd")
                        r.until(lambda: r.StepNo == 0)
                    r.pulse("StartCmd")
                    r.until(lambda: r.done == 1)
                    self.assertEqual(r.pos, 0)


class HomeInterlocks(unittest.TestCase):
    def away(self, **inputs):
        r = Rig("5/3 giữa đóng", pos=STROKE // 2, **inputs)
        r.spool = 0
        r.scan(3)
        return r

    def still(self, r):
        r.scan(20)
        self.assertEqual((r.StepNo, r.RetractOut, r.pos), (0, False, STROKE // 2))

    def test_home_ok_defaults_to_false(self):
        self.assertIs(Block(ST).v["HomeOk"], False)

    def test_no_home_without_command(self):
        self.still(self.away())

    def test_blocked_command_is_not_remembered(self):
        for name in ("HomeOk", "StopOk"):
            with self.subTest(name):
                r = self.away(**{name: False})
                r.inp["HomeCmd"] = True
                r.scan(3)
                r.inp[name] = True               # đủ điều kiện khi nút vẫn đang giữ
                self.still(r)

    def test_home_button_held_at_power_up(self):
        self.still(self.away(HomeCmd=True))

    def test_home_button_held_through_reset(self):
        r = Rig("5/3 giữa đóng")
        r.go_to(10)
        r.inp["StopOk"] = False
        r.scan(2)
        r.inp.update(StopOk=True, HomeCmd=True)
        r.scan(2)
        self.assertEqual(r.StepNo, 900)          # phải reset trước, về gốc không xóa lỗi
        r.pulse("ResetCmd")
        r.scan(20)
        self.assertEqual((r.StepNo, r.RetractOut), (0, False))

    def test_home_ignored_during_cycle_and_at_home(self):
        r = Rig("5/3 giữa đóng")
        r.scan(2)
        r.pulse("HomeCmd")
        self.assertEqual(r.StepNo, 0)
        r.go_to(10)
        r.pulse("HomeCmd")
        self.assertEqual(r.StepNo, 10)

    def test_reset_refused_while_cause_present(self):
        for fail in (fail_stop, fail_sensors):
            with self.subTest(fail.__name__):
                r = Rig("5/3 giữa đóng")
                r.go_to(10)
                code, _ = fail(r)
                r.scan(2)
                r.pulse("ResetCmd")
                self.assertEqual((r.StepNo, r.FaultCode), (900, code))


class NormalCycle(unittest.TestCase):
    def test_cycle(self):
        for valve in VALVES:
            with self.subTest(valve):
                r = Rig(valve, HomeOk=False)     # chu trình thường không cần HomeOk
                r.scan(2)
                r.pulse("StartCmd")
                seen = []
                while not r.done:
                    if not seen or seen[-1] != r.StepNo:
                        seen.append(r.StepNo)
                    r.scan()
                r.scan(5)
                self.assertEqual(seen, [10, 20, 30])
                self.assertEqual((r.done, r.StepNo, r.pos), (1, 0, 0))


if __name__ == "__main__":
    unittest.main()
