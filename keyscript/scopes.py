"""各类作用域：if / loop / for / switch / try / func / class / 热键 / #HotIf。

每个作用域都是一个 Node（能渲染成源码），同时又是 Stmts（能继续链式加语句）。
"""
from __future__ import annotations

from .core import Stmts
from .emit import INDENT, AhkError, Expr, Node, Scope, lit

__all__ = [
    "IfScope", "WhileScope", "LoopScope", "ForScope", "SwitchScope", "CaseScope",
    "TryScope", "FuncScope", "MethodScope", "ClassScope", "PropertyScope",
    "HotkeyScope", "HotIfScope", "PlainBlock",
]


def _value(x) -> str:
    """变量名裸写，其他走字面量。用于 loop parse 这类要变量名的地方。"""
    if isinstance(x, Expr):
        return x.code
    if isinstance(x, str) and x.isidentifier():
        return x
    return lit(x)


class _Scoped(Stmts, Node):
    """所有带 body 的作用域的共同底座。"""

    def __init__(self, parent):
        self.parent = parent
        self.body = []

    def __repr__(self):
        return f"<{type(self).__name__} {len(self.body)} 条>"


# --------------------------------------------------------------------------- 条件 / 循环


class IfScope(_Scoped):
    def __init__(self, cond, parent):
        super().__init__(parent)
        self.cond = lit(cond)
        self.orelse: _Scoped | IfScope | None = None

    def else_(self):
        node = _Scoped(self.parent)
        self.orelse = node
        return node

    def else_if_(self, cond):
        node = IfScope(cond, self.parent)
        self.orelse = node
        return node

    def render(self, lvl=0, lead=""):
        pad = INDENT * lvl
        head = (lead or "if ") + f"({self.cond}) {{"
        out = [pad + head]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        other = self.orelse
        if other is None:
            out.append(pad + "}")
        elif isinstance(other, IfScope):
            out.extend(other.render(lvl, "} else if "))
        else:
            out.append(pad + "} else {")
            for n in other.body:
                out.extend(n.render(lvl + 1))
            out.append(pad + "}")
        return out


class WhileScope(_Scoped):
    def __init__(self, cond, parent):
        super().__init__(parent)
        self.cond = lit(cond)

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [f"{pad}while ({self.cond}) {{"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class LoopScope(_Scoped):
    def __init__(self, parent, count=None, parse=None, files=None, read=None, reg=None):
        super().__init__(parent)
        if parse is not None:
            text, delim, omit = (list(parse) + [None, None])[:3]
            sep = "\n" if delim is None else delim
            head = f"loop Parse, {_value(text)}, {lit(sep)}"
            if omit is not None:
                head += f", {lit(omit)}"
        elif files is not None:
            pattern, mode = files
            head = f"loop Files, {lit(pattern)}"
            if mode:
                head += f", {lit(mode)}"
        elif read is not None:
            head = f"loop Read, {_value(read)}"
        elif reg is not None:
            key, mode = reg
            head = f"loop Reg, {lit(key)}"
            if mode:
                head += f", {lit(mode)}"
        elif count is None:
            head = "loop"
        else:
            head = f"loop {lit(count)}"
        self.header = head

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [f"{pad}{self.header} {{"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class ForScope(_Scoped):
    def __init__(self, key_var, val_var, iterable, parent):
        super().__init__(parent)
        target = _value(iterable)
        if val_var is None:
            self.header = f"for {key_var} in {target}"
        else:
            self.header = f"for {key_var}, {val_var} in {target}"

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [f"{pad}{self.header} {{"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class CaseScope(_Scoped):
    def __init__(self, values, parent):
        super().__init__(parent)
        self.values = [lit(v) for v in values]

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [f"{pad}case {', '.join(self.values)}:"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        return out


class SwitchScope(_Scoped):
    def __init__(self, value, parent):
        super().__init__(parent)
        self.value = lit(value)
        self.cases: list[CaseScope] = []
        self.default: _Scoped | None = None

    def case_(self, *values):
        node = CaseScope(values, self)
        self.cases.append(node)
        return node

    def default_(self):
        node = _Scoped(self)
        self.default = node
        return node

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [f"{pad}switch {self.value} {{"]
        for case in self.cases:
            out.extend(case.render(lvl + 1))
        if self.default is not None:
            out.append(INDENT * (lvl + 1) + "default:")
            for n in self.default.body:
                out.extend(n.render(lvl + 2))
        out.append(pad + "}")
        return out


class CatchScope(_Scoped):
    """catch 块。额外提供 finally_()，这样 try 三段能一条链写完。"""

    def __init__(self, owner: "TryScope"):
        super().__init__(owner.parent)
        self.owner = owner

    def finally_(self):
        return self.owner.finally_()


class TryScope(_Scoped):
    def __init__(self, parent):
        super().__init__(parent)
        self.catch_body: CatchScope | None = None
        self.catch_var: str | None = None
        self.catch_class: str | None = None
        self.finally_body: _Scoped | None = None

    def catch_(self, var="err", error_class="Error"):
        """catch 块。error_class 默认 Error —— 省略会让 AHK 出警告并弹窗。"""
        self.catch_body = CatchScope(self)
        self.catch_var = var
        self.catch_class = error_class
        return self.catch_body

    def finally_(self):
        self.finally_body = _Scoped(self)
        return self.finally_body

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [pad + "try {"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        if self.catch_body is not None:
            head = "} catch"
            if self.catch_class:
                head += f" {self.catch_class}"
            if self.catch_var:
                head += f" as {self.catch_var}"
            out.append(pad + head + " {")
            for n in self.catch_body.body:
                out.extend(n.render(lvl + 1))
        if self.finally_body is not None:
            out.append(pad + "} finally {")
            for n in self.finally_body.body:
                out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class PlainBlock(_Scoped):
    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [pad + "{"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


# --------------------------------------------------------------------------- 函数 / 类


class FuncScope(_Scoped):
    """具名函数定义。defer=True 时被推到脚本末尾渲染。"""

    def __init__(self, name, params, parent, defer=True):
        super().__init__(parent)
        self.name = name
        self.params = list(params)
        self._defer = defer

    def attach(self, script):
        if self._defer:
            script.deferred.append(self)

    def render(self, lvl=0):
        pad = INDENT * lvl
        out = [f"{pad}{self.name}({', '.join(self.params)}) {{"]
        if not self.body:
            out.append(INDENT * (lvl + 1) + "; 空函数")
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class MethodScope(_Scoped):
    """类里的方法。header 带缩进由 ClassScope 统一处理。"""

    def __init__(self, name, params, parent, static=False):
        super().__init__(parent)
        self.name = name
        self.params = list(params)
        self.static = static

    def render(self, lvl=0):
        pad = INDENT * lvl
        kw = "static " if self.static else ""
        out = [f"{pad}{kw}{self.name}({', '.join(self.params)}) {{"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class PropertyScope(_Scoped):
    """v2 属性：Name { get { } set { } }。"""

    def __init__(self, name, parent, static=False):
        super().__init__(parent)
        self.name = name
        self.static = static
        self.getter: _Scoped | None = None
        self.setter: _Scoped | None = None

    def get(self):
        self.getter = _Scoped(self.parent)
        return self.getter

    def set_(self):
        self.setter = _Scoped(self.parent)
        return self.setter

    def render(self, lvl=0):
        pad = INDENT * lvl
        kw = "static " if self.static else ""
        out = [f"{pad}{kw}{self.name} {{"]
        if self.getter is not None:
            out.append(INDENT * (lvl + 1) + "get {")
            for n in self.getter.body:
                out.extend(n.render(lvl + 2))
            out.append(INDENT * (lvl + 1) + "}")
        if self.setter is not None:
            out.append(INDENT * (lvl + 1) + "set {")
            for n in self.setter.body:
                out.extend(n.render(lvl + 2))
            out.append(INDENT * (lvl + 1) + "}")
        out.append(pad + "}")
        return out


class ClassScope(_Scoped):
    def __init__(self, name, base, parent):
        super().__init__(parent)
        self.name = name
        self.base = base

    def method(self, name, *params, static=False):
        sig = list(params)
        node = MethodScope(name, sig, self, static=static)
        self.body.append(node)
        return node

    def ctor(self, *params, **defaults):
        sig = list(params) + [f"{k} := {lit(v)}" for k, v in defaults.items()]
        node = MethodScope("__New", sig, self)
        self.body.append(node)
        return node

    def prop(self, name, static=False):
        node = PropertyScope(name, self, static=static)
        self.body.append(node)
        return node

    def field(self, name, value):
        """static 字段：class X { static Count := 0 }"""
        from .emit import Lines
        self.body.append(Lines(f"static {name} := {lit(value)}"))
        return self

    def render(self, lvl=0):
        pad = INDENT * lvl
        head = f"{pad}class {self.name}"
        if self.base:
            head += f" extends {self.base}"
        out = [head + " {"]
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


# --------------------------------------------------------------------------- 热键


class HotkeyScope(_Scoped):
    """^!s:: { ... }"""

    def __init__(self, spec, options, parent):
        super().__init__(parent)
        from .keys import combo
        self.spec = spec if spec.startswith("::") else combo(spec)
        self.options = options

    def render(self, lvl=0):
        pad = INDENT * lvl
        head = self.options + self.spec
        if head.endswith("::"):
            head = head[:-2]
        out = [f"{pad}{head}:: {{"]
        if not self.body:
            out.append(INDENT * (lvl + 1) + "; 空热键")
        for n in self.body:
            out.extend(n.render(lvl + 1))
        out.append(pad + "}")
        return out


class HotIfScope(Node):
    """#HotIf 上下文。cond 为 None 即重置。

    #HotIf 块里只能放热键 / 热字符串 / 函数定义，所以这里只暴露这几个动作，
    不放通用语句动词，避免生成运行不到的死代码。
    """

    def __init__(self, cond, parent):
        self.cond = cond
        self.parent = parent
        self.body = []

    def add(self, node):
        self.body.append(node)

    def hotkey(self, spec, options=""):
        node = HotkeyScope(spec, options, self.parent)
        self.body.append(node)
        return node

    def hotkeys(self, mapping):
        for spec, handler in mapping.items():
            handler(self.hotkey(spec))
        return self

    def hotstring(self, trigger, replacement, options=""):
        from .emit import Lines
        self.body.append(Lines(f":{options}:{trigger}::{replacement}"))
        return self

    def end(self):
        return self.parent

    def render(self, lvl=0):
        out: list[str] = []
        if self.cond is None:
            out.append("#HotIf")
        else:
            # 条件本身是 AHK 表达式，不能当字符串字面量
            text = self.cond.code if isinstance(self.cond, Expr) else str(self.cond)
            out.append("#HotIf " + text)
        for n in self.body:
            out.extend(n.render(0))
        if self.cond is not None:
            out.append("#HotIf")
        return out
