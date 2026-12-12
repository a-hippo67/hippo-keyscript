"""keyscript —— AutoHotkey v2 的 Python 链式前端。

前端只做「描述」，后端仍是货真价实的 AutoHotkey：生成的 .ahk 代码交给
AutoHotkey64.exe 执行，热键、GUI、COM 全都是原生速度与原生能力。

    from keyscript import Script, Keys, F, A, V, Expr

    s = (Script("demo")
         .requires("v2.0")
         .single_instance()
         .hotkey("^!s")
             .send("Hello")
             .sleep(120)
             .send("^s")
         .hotkey("#n").run("notepad.exe"))

    s.save("demo.ahk")     # 看看生成的东西
    print(s.check())        # 纯语法校验
    s.start()               # 常驻运行

设计上的三条线：
    Script      链式描述器，负责拼出语句树
    Session     执行器，负责落盘 + 起 AutoHotkey64.exe + 收结果
    coverage    功能地图，保证 AHK 的能力面没有被漏掉
"""
from .core import Script, Stmts
from .emit import AhkError, Expr, lit, map_, q
from .funcs import A, Bound, F, V, raw_expr
from .keys import Keys, combo, key_name, sendable
from .runner import RunResult, Session, find_ahk
from .scopes import (
    ClassScope, ForScope, FuncScope, HotIfScope, HotkeyScope, IfScope,
    LoopScope, MethodScope, PlainBlock, PropertyScope, SwitchScope, TryScope,
    WhileScope,
)
from . import coverage

__version__ = "1.0.0"

__all__ = [
    "Script", "Stmts",
    "Keys", "combo", "key_name", "sendable",
    "F", "A", "V", "Expr", "lit", "q", "map_", "raw_expr", "Bound",
    "Session", "RunResult", "find_ahk",
    "IfScope", "LoopScope", "ForScope", "WhileScope", "TryScope", "SwitchScope",
    "FuncScope", "MethodScope", "ClassScope", "PropertyScope",
    "HotkeyScope", "HotIfScope", "PlainBlock",
    "coverage", "AhkError",
]


def script(name: str = "", title: str = "") -> Script:
    """s = script("myTool").requires("v2.0")..."""
    s = Script(name, title)
    s.requires("v2.0")
    return s
