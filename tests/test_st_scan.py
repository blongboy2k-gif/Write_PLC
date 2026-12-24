"""Trình mô phỏng: kiểm tra chính công cụ, để kết quả của ba khối đáng tin."""
import unittest

from st_scan import Program, Sim, StError


def program(declarations, body):
    return Program(f"FUNCTION_BLOCK T {declarations} {body} END_FUNCTION_BLOCK")


class TrinhMoPhong(unittest.TestCase):
    def value(self, typ, expression):
        return Sim(program(f"VAR_OUTPUT X : {typ}; END_VAR", f"X := {expression};")).scan().X

    def test_ton(self):
        """TON: bật khi đủ PT, tắt ngay khi IN tắt"""
        s = Sim(program("VAR_INPUT A : BOOL; END_VAR VAR_OUTPUT Q : BOOL; END_VAR "
                        "VAR T1 : TON; END_VAR", "T1(IN := A, PT := T#30ms); Q := T1.Q;"))
        self.assertEqual([s.scan(A=a).Q for a in (True,) * 4 + (False, True)],
                         [False, False, False, True, False, False])

    def test_r_trig(self):
        """R_TRIG: một xung cho mỗi cạnh lên"""
        s = Sim(program("VAR_INPUT A : BOOL; END_VAR VAR_OUTPUT Q : BOOL; END_VAR "
                        "VAR E : R_TRIG; END_VAR", "E(CLK := A); Q := E.Q;"))
        self.assertEqual([s.scan(A=a).Q for a in (False, True, True, False, True)],
                         [False, True, False, False, True])

    def test_precedence(self):
        """Thứ tự ưu tiên phép toán theo IEC 61131-3"""
        self.assertTrue(self.value("BOOL", "TRUE OR FALSE AND FALSE"))
        self.assertTrue(self.value("BOOL", "NOT FALSE AND 1 + 2 * 3 = 7"))
        self.assertEqual(self.value("INT", "10 - 3 - 2"), 5)
        self.assertEqual(self.value("INT", "-7 / 2"), -3)
        self.assertEqual(self.value("INT", "-7 MOD 2"), -1)

    def test_time_literal(self):
        """Hằng TIME đổi đúng ra mili giây"""
        self.assertEqual(self.value("TIME", "T#1m2s500ms"), 62_500)

    def test_runtime_errors(self):
        """Tràn INT và chia cho 0 bị báo lỗi, không bỏ qua"""
        for expression in ("30000 + 30000", "1 / 0"):
            with self.subTest(expression), self.assertRaises(StError):
                self.value("INT", expression)

    def test_rejects_bad_code(self):
        """Sai kiểu, chưa khai báo, thiếu dấu, cú pháp lạ đều bị từ chối"""
        for body in ("X := 1.5;", "X := TRUE;", "Y := 1;", "X := 1", "IF X THEN X := 1; END_IF;",
                     "WHILE TRUE DO X := 1; END_WHILE;", "X := X + 1.0;"):
            with self.subTest(body), self.assertRaises(StError):
                program("VAR X : INT; END_VAR", body)
