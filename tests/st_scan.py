"""Trình mô phỏng ST nhỏ, chỉ dùng thư viện chuẩn của Python.

Đọc thẳng file .st và chạy từng vòng quét với đồng hồ giả lập. Chỉ hỗ trợ phần
ngôn ngữ mà các khối mẫu đang dùng: BOOL/INT/REAL/TIME, IF, CASE, gán, gọi TON và
R_TRIG, INT_TO_REAL. Gặp cú pháp khác hoặc sai kiểu thì báo StError, không đoán.

Đây KHÔNG phải trình biên dịch của hãng: xem mục "Mức kiểm tra" trong README.
"""
import re
import struct
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / ".claude/skills/write-plc/assets"


class StError(Exception):
    """Lỗi cú pháp, sai kiểu hoặc lỗi khi chạy (tràn INT, chia cho 0)."""


# ---------------------------------------------------------------- kiểu dữ liệu
def to_int(value):
    if not -32768 <= value <= 32767:
        raise StError(f"tràn INT: {value}")
    return value


def to_real(value):
    """Làm tròn về REAL 32-bit như trên PLC."""
    try:
        return struct.unpack("<f", struct.pack("<f", value))[0]
    except OverflowError:
        raise StError(f"tràn REAL: {value}") from None


DEFAULTS = {"BOOL": False, "INT": 0, "REAL": 0.0, "TIME": 0}
TIME_UNITS = {"d": 86_400_000, "h": 3_600_000, "m": 60_000, "s": 1000, "ms": 1}


def parse_time(text):
    body = text.split("#", 1)[1].lower().replace("_", "")
    parts = re.findall(r"(\d+(?:\.\d+)?)(ms|d|h|m|s)", body)
    if not parts or "".join(n + u for n, u in parts) != body:
        raise StError(f"hằng TIME sai: {text}")
    return round(sum(float(n) * TIME_UNITS[u] for n, u in parts))


# ------------------------------------------------------------------ khối chuẩn
class RTrig:
    TYPES = {"CLK": "BOOL", "Q": "BOOL"}
    INPUTS = ("CLK",)

    def __init__(self):
        self.CLK = self.Q = self._last = False

    def call(self, now):
        self.Q = self.CLK and not self._last
        self._last = self.CLK


class Ton:
    TYPES = {"IN": "BOOL", "PT": "TIME", "Q": "BOOL", "ET": "TIME"}
    INPUTS = ("IN", "PT")

    def __init__(self):
        self.IN = self.Q = False
        self.PT = self.ET = 0
        self._start = None

    def call(self, now):
        if not self.IN:
            self._start, self.ET, self.Q = None, 0, False
            return
        if self._start is None:
            self._start = now
        self.ET = min(now - self._start, self.PT)
        self.Q = now - self._start >= self.PT


STANDARD_FBS = {"R_TRIG": RTrig, "TON": Ton}

# --------------------------------------------------------------------- tách từ
TOKEN = re.compile(
    r"""(?P<skip>\s+|\(\*.*?\*\)|//[^\n]*)
      |(?P<time>(?:TIME|T)\#[0-9a-z_.]+)
      |(?P<real>\d+\.\d+(?:E[+-]?\d+)?)
      |(?P<int>\d+)
      |(?P<name>[A-Z_]\w*)
      |(?P<op>:=|<>|<=|>=|[-+*/=<>():;,.])""",
    re.X | re.S | re.I,
)
KEYWORDS = set(
    "FUNCTION_BLOCK END_FUNCTION_BLOCK VAR VAR_INPUT VAR_OUTPUT END_VAR IF THEN ELSIF "
    "ELSE END_IF CASE OF END_CASE AND OR XOR NOT MOD TRUE FALSE".split()
)


def tokenize(text):
    tokens, pos, line = [], 0, 1
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise StError(f"dòng {line}: không hiểu {text[pos:pos + 10]!r}")
        kind, value = m.lastgroup, m.group()
        if kind == "name" and value.upper() in KEYWORDS:
            kind, value = "kw", value.upper()
        if kind != "skip":
            tokens.append((kind, value, line))
        line += value.count("\n")
        pos = m.end()
    return tokens + [("eof", "", line)]


# ------------------------------------------------------- phân tích và kiểm kiểu
COMPARE = {
    "=": lambda a, b: a == b, "<>": lambda a, b: a != b,
    "<": lambda a, b: a < b, ">": lambda a, b: a > b,
    "<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b,
}
LOGIC = {
    "OR": lambda a, b: a or b, "XOR": lambda a, b: a != b, "AND": lambda a, b: a and b,
}


def arithmetic(op, typ, a, b):
    if op == "+":
        value = a + b
    elif op == "-":
        value = a - b
    elif op == "*":
        value = a * b
    else:
        if b == 0:
            raise StError("chia cho 0")
        if typ == "REAL":
            value = a / b
        else:  # INT: phần nguyên cắt về phía 0, MOD cùng dấu với số bị chia
            quotient = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            value = quotient if op == "/" else a - b * quotient
    return to_real(value) if typ == "REAL" else to_int(value)


class Program:
    """Một FUNCTION_BLOCK đã phân tích. Biểu thức là cặp (kiểu, hàm(state))."""

    # Ưu tiên từ thấp đến cao theo IEC 61131-3.
    LEVELS = [("OR",), ("XOR",), ("AND",), ("=", "<>"), ("<", ">", "<=", ">="),
              ("+", "-"), ("*", "/", "MOD")]

    def __init__(self, text):
        self.tokens, self.i = tokenize(text), 0
        self.types, self.initial, self.inputs = {}, {}, []
        self.names = {}          # ST không phân biệt hoa thường
        self.statements = set()  # mọi câu lệnh: (dòng, vị trí)
        self.covered = set()     # câu lệnh đã chạy ít nhất một lần
        self.expect("FUNCTION_BLOCK")
        self.name = self.expect(kind="name")
        while self.peek() in ("VAR", "VAR_INPUT", "VAR_OUTPUT"):
            self.declarations()
        self.body = self.block("END_FUNCTION_BLOCK")
        self.expect("END_FUNCTION_BLOCK")
        self.expect(kind="eof")

    # --- tiện ích
    def peek(self):
        return self.tokens[self.i][1]

    def fail(self, message):
        raise StError(f"dòng {self.tokens[self.i][2]}: {message}")

    def accept(self, *values):
        if self.tokens[self.i][0] in ("kw", "op") and self.peek() in values:
            self.i += 1
            return self.tokens[self.i - 1][1]
        return None

    def expect(self, value=None, kind=None):
        tok = self.tokens[self.i]
        if (value is not None and tok[1] != value) or (kind and tok[0] != kind):
            self.fail(f"cần {value or kind}, gặp {tok[1]!r}")
        self.i += 1
        return tok[1]

    def need(self, wanted, got):
        if wanted != got:
            self.fail(f"sai kiểu: cần {wanted}, gặp {got}")

    # --- khai báo
    def declarations(self):
        section = self.accept("VAR", "VAR_INPUT", "VAR_OUTPUT")
        while not self.accept("END_VAR"):
            name = self.expect(kind="name")
            if name.upper() in self.names:
                self.fail(f"khai báo trùng {name}")
            self.expect(":")
            typ = self.expect(kind="name").upper()
            if typ not in DEFAULTS and typ not in STANDARD_FBS:
                self.fail(f"kiểu chưa hỗ trợ: {typ}")
            self.names[name.upper()] = name
            self.types[name] = typ
            if self.accept(":="):
                got, value = self.expression()
                self.need(typ, got)
                self.initial[name] = value({})
            elif typ in DEFAULTS:
                self.initial[name] = DEFAULTS[typ]
            self.expect(";")
            if section == "VAR_INPUT":
                self.inputs.append(name)

    def variable(self):
        raw = self.expect(kind="name")
        if raw.upper() not in self.names:
            self.fail(f"chưa khai báo {raw}")
        return self.names[raw.upper()]

    # --- câu lệnh
    def block(self, *ends):
        statements = []
        while self.peek() not in ends:
            if self.tokens[self.i][0] == "eof":
                self.fail("thiếu " + "/".join(ends))
            # Trong CASE, một số nguyên mở đầu nhánh kế tiếp.
            if self.tokens[self.i][0] == "int" and "END_CASE" in ends:
                break
            statements.append(self.statement())
        return statements

    def statement(self):
        key = (self.tokens[self.i][2], self.i)
        self.statements.add(key)
        if self.accept("IF"):
            run = self.if_statement()
        elif self.accept("CASE"):
            run = self.case_statement()
        else:
            run = self.assign_or_call()
        self.expect(";")

        def execute(state, now):
            self.covered.add(key)
            run(state, now)
        return execute

    def condition(self):
        typ, value = self.expression()
        self.need("BOOL", typ)
        return value

    def if_statement(self):
        branches, otherwise = [], []
        while True:
            cond = self.condition()
            self.expect("THEN")
            branches.append((cond, self.block("ELSIF", "ELSE", "END_IF")))
            if not self.accept("ELSIF"):
                break
        if self.accept("ELSE"):
            otherwise = self.block("END_IF")
        self.expect("END_IF")

        def run(state, now):
            chosen = next((body for cond, body in branches if cond(state)), otherwise)
            run_all(chosen, state, now)
        return run

    def case_statement(self):
        typ, selector = self.expression()
        self.need("INT", typ)
        self.expect("OF")
        branches, otherwise = {}, []
        while self.tokens[self.i][0] == "int":
            labels = [int(self.expect(kind="int"))]
            while self.accept(","):
                labels.append(int(self.expect(kind="int")))
            self.expect(":")
            body = self.block("ELSE", "END_CASE")
            for label in labels:
                if label in branches:
                    self.fail(f"nhãn CASE trùng: {label}")
                branches[label] = body
        if self.accept("ELSE"):
            otherwise = self.block("END_CASE")
        self.expect("END_CASE")
        return lambda state, now: run_all(
            branches.get(selector(state), otherwise), state, now)

    def assign_or_call(self):
        name = self.variable()
        typ = self.types[name]
        if self.accept("("):
            if typ not in STANDARD_FBS:
                self.fail(f"{name} không phải khối hàm")
            return self.call(name, STANDARD_FBS[typ])
        self.expect(":=")
        got, value = self.expression()
        self.need(typ, got)

        def run(state, now):
            state[name] = value(state)
        return run

    def call(self, name, fb):
        args = []
        while not self.accept(")"):
            if args:
                self.expect(",")
            pin = self.expect(kind="name").upper()
            if pin not in fb.INPUTS:
                self.fail(f"{name} không có đầu vào {pin}")
            self.expect(":=")
            typ, value = self.expression()
            self.need(fb.TYPES[pin], typ)
            args.append((pin, value))

        def run(state, now):
            for pin, value in args:
                setattr(state[name], pin, value(state))
            state[name].call(now)
        return run

    # --- biểu thức
    def expression(self, level=0):
        if level == len(self.LEVELS):
            return self.unary()
        left = self.expression(level + 1)
        while op := self.accept(*self.LEVELS[level]):
            left = self.binary(op, left, self.expression(level + 1))
        return left

    def binary(self, op, left, right):
        (typ, a), (right_type, b) = left, right
        self.need(typ, right_type)
        if op in LOGIC:
            self.need("BOOL", typ)
            return "BOOL", lambda s: LOGIC[op](a(s), b(s))
        if op in COMPARE:
            return "BOOL", lambda s: COMPARE[op](a(s), b(s))
        if typ not in ("INT", "REAL") or (op == "MOD" and typ != "INT"):
            self.fail(f"phép {op} không dùng cho {typ}")
        return typ, lambda s: arithmetic(op, typ, a(s), b(s))

    def unary(self):
        if self.accept("NOT"):
            typ, value = self.unary()
            self.need("BOOL", typ)
            return "BOOL", lambda s: not value(s)
        if self.accept("-"):
            typ, value = self.unary()
            if typ not in ("INT", "REAL"):
                self.fail(f"dấu trừ không dùng cho {typ}")
            return typ, lambda s: arithmetic("-", typ, 0, value(s))
        return self.primary()

    def primary(self):
        if self.accept("("):
            inner = self.expression()
            self.expect(")")
            return inner
        if word := self.accept("TRUE", "FALSE"):
            return "BOOL", lambda s: word == "TRUE"
        kind, text, _ = self.tokens[self.i]
        if kind in ("int", "real", "time"):
            self.i += 1
            typ, value = {
                "int": lambda: ("INT", to_int(int(text))),
                "real": lambda: ("REAL", to_real(float(text))),
                "time": lambda: ("TIME", parse_time(text)),
            }[kind]()
            return typ, lambda s: value
        if kind == "name" and text.upper() == "INT_TO_REAL":
            self.i += 1
            self.expect("(")
            typ, value = self.expression()
            self.need("INT", typ)
            self.expect(")")
            return "REAL", lambda s: to_real(value(s))
        name = self.variable()
        typ = self.types[name]
        if typ in STANDARD_FBS:
            self.expect(".")
            pin = self.expect(kind="name").upper()
            if pin not in STANDARD_FBS[typ].TYPES:
                self.fail(f"{typ} không có chân {pin}")
            return STANDARD_FBS[typ].TYPES[pin], lambda s: getattr(s[name], pin)
        return typ, lambda s: s[name]


def run_all(statements, state, now):
    for statement in statements:
        statement(state, now)


# ------------------------------------------------------------------- mô phỏng
PROGRAMS = {}


def load(name):
    if name not in PROGRAMS:
        PROGRAMS[name] = Program((ASSETS / f"{name}.st").read_text(encoding="utf-8"))
    return PROGRAMS[name]


class Sim:
    """Một instance của khối. Tín hiệu vào giữ nguyên giữa các vòng quét như dây thật."""

    def __init__(self, program, scan_ms=10, **inputs):
        self.program = load(program) if isinstance(program, str) else program
        self.scan_ms, self.now, self.wires = scan_ms, 0, {}
        self.set(**inputs)
        self.restart()

    def restart(self):
        """Khởi động lại nguội: mọi biến về giá trị đầu, tín hiệu vào vẫn như cũ."""
        self.state = dict(self.program.initial)
        for name, typ in self.program.types.items():
            if typ in STANDARD_FBS:
                self.state[name] = STANDARD_FBS[typ]()

    def set(self, **inputs):
        for name, value in inputs.items():
            if name not in self.program.inputs:
                raise StError(f"{self.program.name} không có đầu vào {name}")
            typ = self.program.types[name]
            if (typ == "BOOL") != isinstance(value, bool):
                raise StError(f"{name} cần kiểu {typ}")
            if typ == "INT":
                value = to_int(value)
            elif typ == "REAL":
                value = to_real(value)
            self.wires[name] = value

    def scan(self, count=1, **inputs):
        """Đổi tín hiệu vào rồi chạy `count` vòng quét."""
        self.set(**inputs)
        for _ in range(count):
            self.now += self.scan_ms
            self.state.update(self.wires)
            run_all(self.program.body, self.state, self.now)
        return self

    def run(self, ms, **inputs):
        """Chạy đủ số vòng quét cho `ms` mili giây."""
        return self.scan(ms // self.scan_ms, **inputs)

    def __getattr__(self, name):
        try:
            return self.__dict__["state"][name]
        except KeyError:
            raise AttributeError(name) from None
