"""AHK v2 源码的原子构件：字面量、表达式、语句块渲染。

这一层不认识「热键」「GUI」这些概念，只负责把 Python 值变成合法 AHK v2 文本，
以及把树状语句结构渲染成带缩进的源码行。
"""
from __future__ import annotations

import math

INDENT = "    "


class AhkError(Exception):
    """生成不出合法 AHK 代码时抛出（不是 AHK 自己运行报的错）。"""


# --------------------------------------------------------------------------- 字面量

# AHK v2 的转义前缀是反引号：内嵌双引号写 `" ，反引号自身写 `` ，换行 `n
# 分号必须转义：AHK 把「空白 + ;」当行内注释，即便在字符串里也一样
_ESCAPES = {'"': '`"', "`": "``", ";": "`;",
            "\n": "`n", "\r": "`r", "\t": "`t"}


def q(text: str) -> str:
    """把 Python 字符串变成 AHK v2 双引号字符串字面量。"""
    if not isinstance(text, str):
        raise AhkError(f"q() 需要 str，收到 {type(text).__name__}")
    return '"' + "".join(_ESCAPES.get(ch, ch) for ch in text) + '"'


class Expr:
    """一段 AHK 表达式，可以直接参与 Python 侧的四则与比较运算。

        Expr("A_ScreenWidth") / 2        -> (A_ScreenWidth / 2)
        F.sub_str(name, 1, 3) == "abc"   -> (SubStr(name, 1, 3) == "abc")
    """

    __slots__ = ("code",)

    def __init__(self, code):
        self.code = str(code)

    # ---- 显示 ----
    def __str__(self):
        return self.code

    def __repr__(self):
        return f"Expr({self.code!r})"

    # ---- 算术 ----
    def _bin(self, op, other):
        return Expr(f"({self.code} {op} {lit(other)})")

    def __add__(self, o): return self._bin("+", o)
    def __radd__(self, o): return Expr(f"({lit(o)} + {self.code})")
    def __sub__(self, o): return self._bin("-", o)
    def __rsub__(self, o): return Expr(f"({lit(o)} - {self.code})")
    def __mul__(self, o): return self._bin("*", o)
    def __rmul__(self, o): return Expr(f"({lit(o)} * {self.code})")
    def __truediv__(self, o): return self._bin("/", o)
    def __rtruediv__(self, o): return Expr(f"({lit(o)} / {self.code})")
    def __floordiv__(self, o): return self._bin("//", o)
    def __rfloordiv__(self, o): return Expr(f"({lit(o)} // {self.code})")
    def __mod__(self, o): return self._bin("Mod", o)
    def __pow__(self, o): return self._bin("**", o)
    def __neg__(self): return Expr(f"-({self.code})")
    def __invert__(self): return Expr(f"!({self.code})")

    # ---- 比较（注意：重载后 Expr 不再适合放进 set/dict）----
    def __eq__(self, o): return Expr(f"({self.code} = {lit(o)})")     # 大小写不敏感
    def __ne__(self, o): return Expr(f"({self.code} != {lit(o)})")
    def __lt__(self, o): return Expr(f"({self.code} < {lit(o)})")
    def __le__(self, o): return Expr(f"({self.code} <= {lit(o)})")
    def __gt__(self, o): return Expr(f"({self.code} > {lit(o)})")
    def __ge__(self, o): return Expr(f"({self.code} >= {lit(o)})")

    __hash__ = None  # 比较被重载，hash 无意义

    # ---- 逻辑 / 其他 ----
    def and_(self, *others):
        return Expr("(" + " && ".join([self.code] + [lit(o) for o in others]) + ")")

    def or_(self, *others):
        return Expr("(" + " || ".join([self.code] + [lit(o) for o in others]) + ")")

    def cat(self, *others):
        """AHK 的隐式拼接（空格连接）。"""
        return Expr("(" + " ".join([self.code] + [lit(o) for o in others]) + ")")

    def attr(self, name):
        return Expr(f"({self.code}).{name}")

    def index(self, key):
        return Expr(f"({self.code})[{lit(key)}]")

    def call(self, *args):
        return Expr(f"({self.code})({', '.join(lit(a) for a in args)})")


def lit(value) -> str:
    """任意 Python 值 -> AHK 表达式文本。"""
    if isinstance(value, Expr):
        return value.code
    if value is None:
        return '""'
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise AhkError(f"AHK 没有 NaN/Inf 字面量：{value!r}")
        return repr(value)
    if isinstance(value, str):
        return q(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(lit(v) for v in value) + "]"
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            if not isinstance(k, str) or not k.isidentifier():
                raise AhkError(f"对象字面量的键必须是标识符：{k!r}（任意键请用 map_()）")
            parts.append(f"{k}: {lit(v)}")
        return "{" + ", ".join(parts) + "}"
    raise AhkError(f"不认识的类型：{type(value).__name__}")


def map_(pairs) -> Expr:
    """任意键的映射：Map("a", 1, "b", 2)。pairs 可以是 dict，或 [k, v] 序列。"""
    items = pairs.items() if isinstance(pairs, dict) else pairs
    flat = []
    for k, v in items:
        flat.append(lit(k))
        flat.append(lit(v))
    return Expr("Map(" + ", ".join(flat) + ")")


# --------------------------------------------------------------------------- 语句树


class Node:
    """源码树节点。render(lvl) 返回该缩进层级下的完整行列表。"""

    def render(self, lvl: int = 0) -> list[str]:  # pragma: no cover
        raise NotImplementedError


class Lines(Node):
    """一到多行原样文本。空字符串渲染成空行（不带缩进）。"""

    __slots__ = ("parts",)

    def __init__(self, *parts):
        self.parts = parts

    def render(self, lvl=0):
        pad = INDENT * lvl
        return [(pad + p) if p else "" for p in self.parts]


class Scope(Node):
    """`header {` ... `}` 结构。子节点是 Node。"""

    __slots__ = ("header", "footer", "body")

    def __init__(self, header="", footer="}"):
        self.header = header
        self.footer = footer
        self.body: list[Node] = []

    def add(self, node):
        self.body.append(node)
        return self

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [pad + self.header + " {"]
        for node in self.body:
            out.extend(node.render(lvl + 1))
        out.append(pad + self.footer)
        return out


class OpenScope(Node):
    """没有大括号的「作用域」，用于 #HotIf 这类靠状态生效的指令。"""

    __slots__ = ("body",)

    def __init__(self):
        self.body: list[Node] = []

    def add(self, node):
        self.body.append(node)
        return self

    def render(self, lvl=0):
        out = []
        for node in self.body:
            out.extend(node.render(lvl))
        return out
