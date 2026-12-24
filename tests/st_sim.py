"""Trình thông dịch ST rất nhỏ, đủ để chạy các khối mẫu theo từng vòng quét.

Chỉ hỗ trợ: BOOL/INT/TIME, gán, IF, CASE, gọi FB, TON và R_TRIG. Gặp cú pháp lạ thì báo lỗi.
Đây không phải trình biên dịch của hãng: chạy đúng ở đây không thay cho biên dịch trong IDE.
"""
import re

TOKEN = re.compile(
    r"\s+|\(\*.*?\*\)|(?P<time>T#(?:\d+(?:ms|s|m))+)|(?P<num>\d+)"
    r"|(?P<id>[A-Za-z_]\w*)|(?P<op>:=|<>|<=|>=|[-+=<>():;,.])", re.S)
UNIT = {"ms": 1, "s": 1000, "m": 60000}


def tokenize(text):
    pos, out = 0, []
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise SyntaxError(f"ký tự lạ: {text[pos:pos + 20]!r}")
        if m.lastgroup:
            out.append((m.lastgroup, m.group()))
        pos = m.end()
    return out + [("eof", "")]


class RTrig:
    def __init__(self):
        self.CLK = self.Q = self.prev = False

    def call(self, now):
        self.Q = self.CLK and not self.prev
        self.prev = self.CLK


class Ton:
    def __init__(self):
        self.IN = self.Q = False
        self.PT = self.ET = 0
        self.start = None

    def call(self, now):
        if not self.IN:
            self.start, self.ET, self.Q = None, 0, False
            return
        if self.start is None:
            self.start = now
        self.ET = min(now - self.start, self.PT)
        self.Q = self.ET >= self.PT


FBS = {"R_TRIG": RTrig, "TON": Ton}
DEFAULTS = {"BOOL": False, "INT": 0, "TIME": 0}


class Block:
    """Một instance của FUNCTION_BLOCK đọc từ file .st."""

    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            self.toks = tokenize(f.read())
        self.i, self.v = 0, {}
        self.want("FUNCTION_BLOCK")
        self.name = self.next()[1]
        while self.peek() in ("VAR", "VAR_INPUT", "VAR_OUTPUT"):
            self.next()
            while not self.accept("END_VAR"):
                self.declare()
        self.body = self.statements("END_FUNCTION_BLOCK")
        self.want("END_FUNCTION_BLOCK")
        self.want("")

    # --- đọc token ---
    def peek(self):
        return self.toks[self.i][1]

    def next(self):
        self.i += 1
        return self.toks[self.i - 1]

    def accept(self, s):
        if self.peek() == s:
            self.i += 1
            return True
        return False

    def want(self, s):
        if not self.accept(s):
            raise SyntaxError(f"cần {s!r}, gặp {self.peek()!r}")

    def declare(self):
        name = self.next()[1]
        self.want(":")
        typ = self.next()[1]
        if name in self.v:
            raise SyntaxError(f"khai báo trùng: {name}")
        self.v[name] = FBS[typ]() if typ in FBS else DEFAULTS[typ]
        if self.accept(":="):
            self.v[name] = self.expr()(0)
        self.want(";")

    def var(self, name):
        if name not in self.v:
            raise SyntaxError(f"biến chưa khai báo: {name}")
        return name

    # --- câu lệnh: mỗi câu biên dịch thành một hàm nhận thời điểm hiện tại ---
    def statements(self, *ends):
        out = []
        while self.peek() not in ends and not (
                "label" in ends and self.toks[self.i][0] == "num"):
            out.append(self.statement())

        def run(now):
            for s in out:
                s(now)
        return run

    def statement(self):
        if self.accept("IF"):
            return self.if_()
        if self.accept("CASE"):
            return self.case()
        kind, name = self.next()
        if kind != "id":
            raise SyntaxError(f"câu lệnh lạ: {name!r}")
        self.var(name)
        if self.accept(":="):
            e = self.expr()
            self.want(";")
            return lambda now: self.v.__setitem__(name, e(now))
        self.want("(")
        fb, args = self.v[name], []
        while not self.accept(")"):
            pin = self.next()[1]
            if not hasattr(fb, pin):
                raise SyntaxError(f"{name} không có chân {pin}")
            self.want(":=")
            args.append((pin, self.expr()))
            self.accept(",")
        self.want(";")

        def call(now):
            for pin, e in args:
                setattr(fb, pin, e(now))
            fb.call(now)
        return call

    def if_(self):
        arms, other = [], None
        while True:
            c = self.expr()
            self.want("THEN")
            arms.append((c, self.statements("ELSIF", "ELSE", "END_IF")))
            if not self.accept("ELSIF"):
                break
        if self.accept("ELSE"):
            other = self.statements("END_IF")
        self.want("END_IF")
        self.want(";")

        def run(now):
            for c, body in arms:
                if c(now):
                    return body(now)
            if other:
                other(now)
        return run

    def case(self):
        sel, arms, other = self.expr(), {}, None
        self.want("OF")
        while self.peek() not in ("ELSE", "END_CASE"):
            labels = [int(self.next()[1])]
            while self.accept(","):
                labels.append(int(self.next()[1]))
            self.want(":")
            body = self.statements("label", "ELSE", "END_CASE")
            for n in labels:
                if n in arms:
                    raise SyntaxError(f"nhãn CASE trùng: {n}")
                arms[n] = body
        if self.accept("ELSE"):
            other = self.statements("END_CASE")
        self.want("END_CASE")
        self.want(";")

        def run(now):
            body = arms.get(sel(now), other)
            if body:
                body(now)
        return run

    # --- biểu thức, theo thứ tự ưu tiên IEC: NOT > so sánh > AND > OR ---
    def expr(self):
        a = self.and_()
        while self.accept("OR"):
            a = (lambda x, y: lambda t: x(t) | y(t))(a, self.and_())
        return a

    def and_(self):
        a = self.compare()
        while self.accept("AND"):
            a = (lambda x, y: lambda t: x(t) & y(t))(a, self.compare())
        return a

    def compare(self):
        a = self.unary()
        ops = {"=": lambda x, y: x == y, "<>": lambda x, y: x != y,
               "<": lambda x, y: x < y, ">": lambda x, y: x > y,
               "<=": lambda x, y: x <= y, ">=": lambda x, y: x >= y}
        if self.peek() in ops:
            f, b = ops[self.next()[1]], self.unary()
            return lambda t: f(a(t), b(t))
        return a

    def unary(self):
        if self.accept("NOT"):
            a = self.unary()
            return lambda t: not a(t)
        if self.accept("("):
            a = self.expr()
            self.want(")")
            return a
        kind, s = self.next()
        if kind == "num":
            return lambda t: int(s)
        if kind == "time":
            ms = sum(int(n) * UNIT[u] for n, u in re.findall(r"(\d+)(ms|s|m)", s))
            return lambda t: ms
        if s in ("TRUE", "FALSE"):
            return lambda t: s == "TRUE"
        if kind != "id":
            raise SyntaxError(f"biểu thức lạ: {s!r}")
        self.var(s)
        if self.accept("."):
            pin, fb = self.next()[1], self.v[s]
            if not hasattr(fb, pin):
                raise SyntaxError(f"{s} không có chân {pin}")
            return lambda t: getattr(fb, pin)
        return lambda t: self.v[s]

    def scan(self, now, **inputs):
        for k, val in inputs.items():
            self.v[self.var(k)] = val
        self.body(now)
