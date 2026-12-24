"""Chạy mọi bài kiểm thử: python tests/run_tests.py

Mã thoát 0 khi tất cả đạt, 1 khi có bài hỏng.
"""
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # không để lại __pycache__ trong repo
import st_scan  # noqa: E402

GROUPS = {"test_st_scan": "Trình mô phỏng", "test_fb_motor": "FB_Motor (động cơ)",
          "test_fb_analog_in": "FB_AnalogIn (analog)",
          "test_fb_clamp_seq": "FB_ClampSeq (tuần tự xi lanh)",
          "test_clampseq": "FB_ClampSeq cùng xi lanh và ba loại van"}


class Report(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.module, self.passed, self.failed = None, 0, 0

    def startTest(self, test):
        super().startTest(test)
        self.before = len(self.failures) + len(self.errors)
        module = type(test).__module__
        if module != self.module:
            self.module = module
            print(f"\n{GROUPS.get(module, module)}")

    def stopTest(self, test):
        ok = len(self.failures) + len(self.errors) == self.before
        self.passed += ok
        self.failed += not ok
        print(f"  {'ĐẠT ' if ok else 'HỎNG'}  {test.shortDescription() or test.id()}")
        super().stopTest(test)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # cửa sổ lệnh Windows
    loader, suite = unittest.TestLoader(), unittest.TestSuite()
    loader.getTestCaseNames = lambda case: [  # giữ thứ tự viết trong file
        name for name in vars(case) if name.startswith("test")]
    files = {p.stem for p in HERE.glob("test_*.py")}
    for name in [g for g in GROUPS if g in files] + sorted(files - GROUPS.keys()):
        suite.addTest(loader.loadTestsFromName(name))

    report, started = Report(), time.perf_counter()
    suite.run(report)

    for test, trace in report.failures + report.errors:
        print(f"\n--- HỎNG: {test}\n{trace}")
    print("\nPhần chương trình ST đã được chạy qua:")
    for name, program in sorted(st_scan.PROGRAMS.items()):
        total, missed = len(program.statements), program.statements - program.covered
        print(f"  {name}: {total - len(missed)}/{total} câu lệnh"
              + (f", chưa chạy ở dòng {sorted({line for line, _ in missed})}" if missed else ""))
    ok = report.testsRun > 0 and report.wasSuccessful()
    print(f"\nKẾT QUẢ: {'ĐẠT' if ok else 'HỎNG'} - {report.passed} đạt, {report.failed} hỏng, "
          f"{time.perf_counter() - started:.1f} giây")
    print("Đây là mô phỏng trên máy tính, không thay cho biên dịch bằng phần mềm của hãng "
          "hay chạy trên PLC thật.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
