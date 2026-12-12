"""链式前端：所有语句动词 + 脚本结构。

动词被放在 Stmts mixin 上，所以任何作用域（热键体、函数体、if 块、GUI 事件）
都能用同一套方法，链式返回值恒为当前作用域：

    (s.hotkey("^!s")
       .global_("counter")
       .set("counter", V("counter") + 1)
       .tooltip(F.format("第 {} 次", V("counter"))))
"""
from __future__ import annotations

import re

from .emit import AhkError, Expr, Lines, Node, Scope, lit, map_
from .funcs import F, V
from .keys import combo, sendable

__all__ = ["Stmts", "Script"]


class Stmts:
    """语句动词集合。子类提供 body: list[Node] 与 parent。"""

    parent = None
    body: list

    # ---------------------------------------------------------------- 内部
    def _push(self, node: Node):
        self.body.append(node)
        return self

    def _stmt(self, *parts):
        return self._push(Lines(*parts))

    @property
    def root(self):
        node = self
        while getattr(node, "parent", None) is not None:
            node = node.parent
        return node

    def end(self):
        """回到上一层作用域。"""
        return self.parent if self.parent is not None else self

    def __getattr__(self, name):
        """动作类 AHK 函数的兜底：s.win_activate(...) -> WinActivate(...)。"""
        if name.startswith("_"):
            raise AttributeError(name)
        from .builtins import ACTION_NAMES

        ahk = ACTION_NAMES.get(name)
        if ahk is None:
            raise AttributeError(
                f"{type(self).__name__} 没有名为 {name!r} 的动词。"
                f"若确实是 AHK 函数，可用 .call_ahk('{name}', ...) 或 F.{name}(...)"
            )

        def action(*args, **kwargs):
            if kwargs:
                raise AhkError(f"{ahk}() 不支持命名参数")
            return self._stmt(f"{ahk}({', '.join(lit(a) for a in args)})")

        action.__name__ = name
        action.ahk = ahk
        action.__doc__ = f"{ahk}(...) 语句"
        return action

    # ---------------------------------------------------------------- 注释 / 逃逸
    def comment(self, text: str):
        """单行注释；含换行则逐行加 ';'。"""
        for line in str(text).splitlines() or [""]:
            self._stmt("; " + line if line else ";")
        return self

    def blank(self, n: int = 1):
        for _ in range(n):
            self._stmt("")
        return self

    def raw(self, *lines: str):
        """原样写入若干行（不缩进处理，按当前层级缩进）。"""
        for line in lines:
            self._stmt(line)
        return self

    def call_ahk(self, func: str, *args):
        """调用任意 AHK 函数并丢弃返回值。"""
        return self._stmt(f"{func}({', '.join(lit(a) for a in args)})")

    def eval_stmt(self, expr):
        """求值一条表达式并丢弃结果（用于就地调用方法）。"""
        return self._stmt(lit(expr))

    # ---------------------------------------------------------------- 变量
    def set(self, target: str, value):
        """target := value"""
        return self._stmt(f"{target} := {lit(value)}")

    def set_expr(self, target: str, op: str, value):
        """复合赋值：+= -= *= /= .= |= &= ^= //= >>= <<="""
        return self._stmt(f"{target} {op} {lit(value)}")

    def inc(self, target: str, by=1):
        return self._stmt(f"{target} += {lit(by)}")

    def unset_(self, target: str):
        return self._stmt(f"{target} := unset")

    def global_(self, *names: str):
        return self._stmt("global " + ", ".join(names))

    def local_(self, *names: str):
        return self._stmt("local " + ", ".join(names))

    def static_(self, name: str, value=None):
        if value is None:
            return self._stmt(f"static {name}")
        return self._stmt(f"static {name} := {lit(value)}")

    def assume_global(self, mode=True):
        return self._stmt("global" if mode else "local")

    # ---------------------------------------------------------------- 控制流
    def if_(self, cond):
        from .scopes import IfScope
        node = IfScope(cond, self)
        self.body.append(node)
        return node

    def while_(self, cond):
        from .scopes import WhileScope
        node = WhileScope(cond, self)
        self.body.append(node)
        return node

    def loop(self, count=None, **kw):
        from .scopes import LoopScope
        node = LoopScope(count=count, parent=self, **kw)
        self.body.append(node)
        return node

    def loop_parse(self, text, delimiter="\n", omit=None):
        """逐行/逐段遍历文本。delimiter 用 Python 写法，如 "\\n" 会生成 AHK 的 `n。"""
        from .scopes import LoopScope
        node = LoopScope(parse=(text, delimiter, omit), parent=self)
        self.body.append(node)
        return node

    def loop_files(self, pattern, mode=""):
        from .scopes import LoopScope
        node = LoopScope(files=(pattern, mode), parent=self)
        self.body.append(node)
        return node

    def loop_read(self, file):
        from .scopes import LoopScope
        node = LoopScope(read=file, parent=self)
        self.body.append(node)
        return node

    def loop_reg(self, key, mode=""):
        from .scopes import LoopScope
        node = LoopScope(reg=(key, mode), parent=self)
        self.body.append(node)
        return node

    def for_each(self, var: str, iterable):
        from .scopes import ForScope
        node = ForScope(var, None, iterable, self)
        self.body.append(node)
        return node

    def for_pairs(self, key_var: str, val_var: str, iterable):
        from .scopes import ForScope
        node = ForScope(key_var, val_var, iterable, self)
        self.body.append(node)
        return node

    def switch_(self, value):
        from .scopes import SwitchScope
        node = SwitchScope(value, self)
        self.body.append(node)
        return node

    def try_(self):
        from .scopes import TryScope
        node = TryScope(self)
        self.body.append(node)
        return node

    def block(self):
        """裸块 { ... }，用于限定局部变量或配合标签。"""
        from .scopes import PlainBlock
        node = PlainBlock(self)
        self.body.append(node)
        return node

    def return_(self, value=None):
        return self._stmt("return" if value is None else f"return {lit(value)}")

    def break_(self, level: int = 1):
        return self._stmt("break" if level == 1 else f"break {level}")

    def continue_(self, level: int = 1):
        return self._stmt("continue" if level == 1 else f"continue {level}")

    def throw_(self, value=None):
        if value is None:
            return self._stmt("throw")
        if isinstance(value, str):
            return self._stmt(f"throw Error({lit(value)})")
        return self._stmt(f"throw {lit(value)}")

    def exit_app(self, code=0):
        return self._stmt(f"ExitApp({lit(code)})")

    # ---------------------------------------------------------------- 等待 / 延时
    def sleep(self, ms):
        return self._stmt(f"Sleep({lit(ms)})")

    wait = sleep

    def sleep_seconds(self, sec):
        return self._stmt(f"Sleep({lit(int(sec * 1000))})")

    def key_wait(self, key: str, options=""):
        """等某个键松开/按下，如 key_wait("ctrl", "L") 等左 Ctrl 松开。"""
        from .keys import hk_name
        return self._stmt(f"KeyWait({lit(hk_name(key))}, {lit(options)})")

    # ---------------------------------------------------------------- 输入模拟
    def send(self, keys, mode=None):
        """发送按键序列。keys 里的 {Enter} {Tab} 等花括号语法原样生效。"""
        fn = {"input": "SendInput", "event": "SendEvent",
              "play": "SendPlay", "text": "SendText"}.get(mode, "Send")
        return self._stmt(f"{fn}({lit(keys)})")

    def type(self, text, mode=None):
        """原样输入文本（不做修饰符/花括号解释）。"""
        return self.send(text, mode="text" if mode is None else mode)

    def send_literal(self, text):
        """把含 ^ ! + # { } 的普通文本安全地发出去。"""
        return self.send(sendable(text))

    def click(self, x=None, y=None, options=None):
        parts = []
        if options:
            parts.append(str(options))
        if x is not None and y is not None:
            parts.append(f"{lit(x)} {lit(y)}")
        elif x is not None:
            parts.append(str(x))
        return self._stmt(f"Click({lit(' '.join(parts))})")

    def mouse_move(self, x, y, speed=None, relative=False):
        args = [lit(x), lit(y), lit(0 if speed is None else speed)]
        if relative:
            args.append(lit("R"))
        return self._stmt(f"MouseMove({', '.join(args)})")

    def mouse_click(self, button="Left", x=None, y=None, count=1):
        args = [lit(button)]
        if x is not None:
            args += [lit(x), lit(y)]
        args.append(lit(count))
        return self._stmt(f"MouseClick({', '.join(args)})")

    # ---------------------------------------------------------------- 输出
    def msgbox(self, text, title=None, options=None):
        args = [lit(text)]
        if title is not None or options is not None:
            args.append(lit("" if options is None else options))
            args.append(lit("" if title is None else title))
        return self._stmt(f"MsgBox({', '.join(args)})")

    def input_box(self, prompt, title=None, default=None, options=None):
        args = [lit(prompt)]
        args.append(lit("" if title is None else title))
        args.append(lit("" if options is None else options))
        args.append(lit("" if default is None else default))
        return self._stmt(f"InputBox({', '.join(args)})")

    def tooltip(self, text, x=None, y=None, which=1):
        args = [lit(text)]
        if x is not None:
            args += [lit(x), lit(y if y is not None else 0), lit(which)]
        return self._stmt(f"ToolTip({', '.join(args)})")

    def tray_tip(self, text, title=None, options=None):
        return self.call_ahk("TrayTip", text, "" if title is None else title,
                             "" if options is None else options)

    def beep(self, freq=None, duration=None):
        if freq is None:
            return self._stmt("SoundBeep()")
        return self.call_ahk("SoundBeep", freq, 0 if duration is None else duration)

    def sound_play(self, file, wait=False):
        return self.call_ahk("SoundPlay", file, 1 if wait else 0)

    def splash(self, text, which=1):
        """启动画面式提示。

        AHK v2 已移除 SplashTextOn，这里用居中的 ToolTip 等效替代
        （同样是无边框、可定位、不抢焦点的临时窗口）。
        """
        return self._stmt(
            f"ToolTip({lit(text)}, A_ScreenWidth // 2, A_ScreenHeight // 3, {lit(which)})")

    def splash_off(self):
        return self._stmt("ToolTip()")

    # ---------------------------------------------------------------- 剪贴板
    def copy(self, text):
        """写入剪贴板。"""
        return self.set("A_Clipboard", text)

    def clipboard_clear(self):
        return self.set("A_Clipboard", "")

    def clipboard_wait(self, timeout=None):
        return self.call_ahk("ClipWait", 0.5 if timeout is None else timeout)

    def echo(self, value=""):
        """把值写到 stdout 并换行 —— 脚本作为子进程跑时用来回传结果。"""
        return self._stmt(f'FileAppend(String({lit(value)}) . "`n", "*")')

    # ---------------------------------------------------------------- 运行 / 窗口
    def run(self, target, args=None, working_dir=None, options=None):
        """生成 AHK 的 Run()。要「真执行整个脚本」用 execute()。"""
        full = target
        if args:
            if isinstance(args, (list, tuple)):
                full = target + " " + " ".join(
                    '"%s"' % a if " " in str(a) else str(a) for a in args)
            else:
                full = f"{target} {args}"
        out = [lit(full)]
        if working_dir is not None or options is not None:
            out.append(lit("" if working_dir is None else working_dir))
        if options is not None:
            out.append(lit(options))
        return self._stmt(f"Run({', '.join(out)})")

    def run_wait(self, target, args=None, working_dir=None, options=None):
        full = target
        if args:
            full = f"{target} {args}"
        out = [lit(full)]
        if working_dir is not None or options is not None:
            out.append(lit("" if working_dir is None else working_dir))
        if options is not None:
            out.append(lit(options))
        return self._stmt(f"RunWait({', '.join(out)})")

    # ---------------------------------------------------------------- 类型分派
    def dispatch(self, obj, method: str, *args):
        """按变量类型调用同名方法（AHK 的多态调用）。"""
        return self._stmt(f"{obj}.{method}({', '.join(lit(a) for a in args)})")

    def has_prop(self, obj, name):
        return self._stmt(f"if {obj}.HasProp({lit(name)})")


class Script(Stmts):
    """AHK v2 脚本。顶层语句（auto-execute 段）与各种结构定义都在这里。"""

    parent = None

    def __init__(self, name: str = "", title: str = ""):
        self.name = name
        self.title = title or name or "keyscript"
        self.body: list[Node] = []
        self.deferred: list[Node] = []      # 函数定义 / 事件回调，渲染在末尾
        self._counter = 0
        self._header_lines: list[str] = []

    # ---------------------------------------------------------------- 命名
    def _auto(self, kind: str) -> str:
        self._counter += 1
        return f"__ks_{kind}_{self._counter}"

    # ---------------------------------------------------------------- 预处理
    def source(self, header=True) -> str:
        lines: list[str] = []
        if header:
            lines.append("; " + "=" * 68)
            lines.append(f"; {self.title}  —— 由 keyscript 生成，请勿手改")
            lines.append("; " + "=" * 68)
        lines.extend(self._header_lines)
        for node in self.body:
            lines.extend(node.render(0))
        if self.deferred:
            lines.append("")
            lines.append("; " + "-" * 68)
            lines.append("; 回调与辅助函数")
            lines.append("; " + "-" * 68)
            for node in self.deferred:
                lines.append("")
                lines.extend(node.render(0))
        # 收尾：压掉多余的连续空行与重复的 #HotIf 重置行
        out: list[str] = []
        for line in lines:
            if line.strip() == "#HotIf" and out and out[-1].strip() == "#HotIf":
                continue
            out.append(line)
        return re.sub(r"\n{4,}", "\n\n\n", "\n".join(out)).rstrip() + "\n"

    def save(self, path) -> str:
        from pathlib import Path
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.source(), encoding="utf-8-sig")
        return str(p)

    # ---------------------------------------------------------------- 直接执行
    def session(self, exe=None, workdir=None, keep_files=False):
        from .runner import Session
        return Session(self, exe=exe, workdir=workdir, keep_files=keep_files)

    def check(self, exe=None, timeout=20.0):
        """语法校验，不产生副作用。返回 RunResult。"""
        with self.session(exe=exe) as ses:
            return ses.check(timeout=timeout)

    def execute(self, exe=None, timeout=10.0):
        """把脚本真跑一遍，返回 RunResult（含 stdout / stderr / 退出码）。

        注意：DSL 里的 .run(...) 生成的是 AHK 的 Run()，不是这个方法。
        """
        with self.session(exe=exe) as ses:
            return ses.run(timeout=timeout)

    def execute_text(self, exe=None, timeout=10.0) -> str:
        """跑一遍并只返回 stdout，出错就抛异常。"""
        return self.execute(exe=exe, timeout=timeout).raise_for_error().stdout

    def start(self, exe=None, workdir=None):
        """后台常驻运行（热键 / 托盘脚本）。"""
        ses = self.session(exe=exe, workdir=workdir, keep_files=True)
        return ses.start()

    # ---------------------------------------------------------------- 指令
    def requires(self, version: str = "v2.0"):
        return self.directive("Requires", f"AutoHotkey {version}")

    def directive(self, name: str, value=""):
        """任意编译期指令：#SingleInstance Force 等。相同指令只写一次。"""
        text = f"#{name} {value}".rstrip()
        if text not in self._header_lines:
            self._header_lines.append(text)
        return self

    def single_instance(self, mode: str = "Force"):
        return self.directive("SingleInstance", mode)

    def no_tray_icon(self):
        return self.directive("NoTrayIcon")

    def warn(self, mode: str = "All"):
        return self.directive("Warn", mode)

    def use_hook(self):
        return self.directive("UseHook", "true")

    def include(self, path: str):
        return self.directive("Include", path)

    def max_threads(self, per_hotkey=None, total=None, buffer=None):
        if per_hotkey is not None:
            self.directive("MaxThreadsPerHotkey", per_hotkey)
        if total is not None:
            self.directive("MaxThreads", total)
        if buffer is not None:
            self.directive("MaxThreadsBuffer", "true" if buffer else "false")
        return self

    # ---------------------------------------------------------------- 全局设置
    def send_mode(self, mode: str = "Input", delay=None, press_duration=None):
        self._stmt(f"SendMode({lit(mode)})")
        if delay is not None:
            self.set_key_delay(delay, delay)
        if press_duration is not None:
            self.call_ahk("SetKeyDelay", -1, -1, press_duration)
        return self

    def set_key_delay(self, delay=None, press_duration=None, play=None):
        return self.call_ahk("SetKeyDelay",
                             -1 if delay is None else delay,
                             -1 if press_duration is None else press_duration,
                             -1 if play is None else play)

    def coord_mode(self, target: str = "Mouse", relative_to: str = "Screen"):
        """CoordMode(TargetType, RelativeTo)：Mouse/Pixel/ToolTip/Caret/Menu。"""
        return self.call_ahk("CoordMode", target, relative_to)

    def title_match(self, mode=2):
        """SetTitleMatchMode：1 前缀 2 包含 3 精确 'RegEx' 正则。"""
        return self.call_ahk("SetTitleMatchMode", mode)

    def working_dir(self, path: str):
        return self.call_ahk("SetWorkingDir", path)

    def persistent(self, on=True):
        return self._stmt(f"Persistent({1 if on else 0})")

    def install_keyboard_hook(self):
        return self._stmt("InstallKeybdHook()")

    def install_mouse_hook(self):
        return self._stmt("InstallMouseHook()")

    def block_input(self, on=True):
        return self._stmt(f"BlockInput({1 if on else 0})")

    # ---------------------------------------------------------------- 热键
    def hotkey(self, spec: str, options: str = ""):
        from .scopes import HotkeyScope
        node = HotkeyScope(spec, options, self)
        self.body.append(node)
        return node

    def hotkeys(self, mapping: dict):
        """一次性声明多个热键：{"^!a": handler, ...}。"""
        for spec, handler in mapping.items():
            node = self.hotkey(spec)
            handler(node)
        return self

    def hotif(self, condition=None):
        """#HotIf 上下文。condition 为 None 表示重置。"""
        from .scopes import HotIfScope
        node = HotIfScope(condition, self)
        self.body.append(node)
        return node

    def hotstring(self, trigger: str, replacement=None, options: str = "",
                  case_sensitive=False, omit_end_char=False, raw=False,
                  code=False):
        """热字符串。

        默认生成 auto-replace 文本行 ``:*:btw::by the way``；
        code=True 时返回作用域，用代码响应（``Hotstring()`` + 回调函数）。
        """
        opts = options
        if case_sensitive:
            opts += "C"
        if omit_end_char:
            opts += "O"
        if raw:
            opts += "R"
        spec = f":{opts}:{trigger}"

        if code or replacement is None:
            from .scopes import FuncScope
            name = self._auto("hs")
            fn = FuncScope(name, ["*"], self)
            self.deferred.append(fn)
            self._stmt(f'Hotstring({lit(spec)}, {name})')
            return fn

        self._stmt(f"{spec}::{replacement}")
        return self

    # ---------------------------------------------------------------- 定时器
    def timer(self, handler=None, period=1000, priority=0, once=False):
        """SetTimer。period 毫秒，once=True 时用负周期只跑一次。"""
        ms = -abs(int(period)) if once else int(period)
        if isinstance(handler, Expr):
            ref = handler.code
        elif isinstance(handler, str):
            ref = handler
        elif callable(handler):
            from .scopes import FuncScope
            name = self._auto("tm")
            fn = FuncScope(name, ["*"], self)
            handler(fn)
            self.deferred.append(fn)
            ref = name
        else:
            raise AhkError("timer() 需要 callable / 函数名 / Expr")
        self._stmt(f"SetTimer({ref}, {lit(ms)}, {lit(priority)})")
        return self

    def timer_off(self, handler):
        ref = handler.code if isinstance(handler, Expr) else str(handler)
        return self._stmt(f"SetTimer({ref}, 0)")

    # ---------------------------------------------------------------- 函数 / 类
    def func(self, name: str, *params, **defaults):
        """定义函数。位置参数即必填形参，关键字参数即带默认值的形参。

            s.func("Greet", "name", greeting="Hello")
            -> Greet(name, greeting := "Hello") { ... }

        变参形参与 AHK 一致写成尾星号：s.func("Sum", "nums*")（也接受 "*nums"）。
        """
        from .scopes import FuncScope
        sig = []
        for p in params:
            sig.append(p[1:] + "*" if p.startswith("*") else p)
        sig += [f"{k} := {lit(v)}" for k, v in defaults.items()]
        node = FuncScope(name, sig, self)
        self.body.append(node)
        return node

    def class_(self, name: str, base: str | None = None):
        from .scopes import ClassScope
        node = ClassScope(name, base, self)
        self.body.append(node)
        return node

    # ---------------------------------------------------------------- 事件钩子
    def on_exit(self, reason_param="ExitReason", code_param="ExitCode"):
        """OnExit 回调。返回函数作用域，往里加清理逻辑。"""
        from .scopes import FuncScope
        name = self._auto("exit")
        fn = FuncScope(name, [reason_param, code_param], self)
        self.body.append(fn)
        self._stmt(f"OnExit({name})")
        return fn

    def on_error(self, message_param="err", mode_param="mode"):
        """OnError 回调。"""
        from .scopes import FuncScope
        name = self._auto("err")
        fn = FuncScope(name, [message_param, mode_param], self)
        self.body.append(fn)
        self._stmt(f"OnError({name})")
        return fn

    def on_message(self, msg_number, callback):
        if isinstance(callback, str):
            ref = callback
        elif isinstance(callback, Expr):
            ref = callback.code
        else:
            from .scopes import FuncScope
            name = self._auto("msg")
            fn = FuncScope(name, ["wParam", "lParam", "msg", "hwnd"], self)
            callback(fn)
            ref = name
        self._stmt(f"OnMessage({lit(msg_number)}, {ref})")
        return self

    # ---------------------------------------------------------------- GUI / 菜单
    def gui(self, title: str = "", options: str = "", var: str | None = None):
        from .gui import GuiBuilder
        return GuiBuilder(self, title, options, var)

    def menu(self, name: str = ""):
        from .gui import MenuBuilder
        return MenuBuilder(self, name)

    # ---------------------------------------------------------------- 线程控制
    def critical(self, on=True):
        return self._stmt(f"Critical({lit('On' if on else 'Off')})")

    def suspend(self, on=True):
        return self._stmt(f"Suspend({1 if on else 0})")

    def pause(self, on=True):
        return self._stmt(f"Pause({1 if on else 0})")

    def reload(self):
        return self._stmt("Reload()")

    def set_timer(self, *args):
        return self.call_ahk("SetTimer", *args)

    # ---------------------------------------------------------------- 结构型
    def region(self, title: str):
        """#region 折叠标记。"""
        return self.raw(f"; #region {title}")

    def end_region(self):
        return self.raw("; #endregion")
