"""热键名、修饰符与 Send 文本的处理。

AHK v2 的键名规则有几处容易记错，这里集中成一处：
  ^ Ctrl   ! Alt   + Shift   # Win   < 左       > 右      * 通配
  非单字符的键名要用花括号包起来：{Enter} {Tab} {F1} {Volume_Mute}
"""
from __future__ import annotations

import re

from .emit import AhkError, q

# 修饰符（前缀）与常量
MOD_CTRL, MOD_ALT, MOD_SHIFT, MOD_WIN = "^", "!", "+", "#"

# AHK 热键前缀字符：^ ! + # ~ * $ < >  以及 #If 用的 &? 不含
_PREFIX_CHARS = set("^!+#~*$<>")

_MODS = {
    "ctrl": "^", "control": "^",
    "alt": "!",
    "shift": "+",
    "win": "#", "super": "#", "meta": "#",
    "lwin": "<#", "rwin": ">#",
    "lctrl": "<^", "rctrl": ">^",
    "lalt": "<!", "ralt": ">!",
    "lshift": "<+", "rshift": ">+",
}

# 常用键名的规范拼写（左边可以随便大小写/下划线，右边必须是 AHK 认识的）
KEY_NAMES = {
    "enter": "Enter", "return": "Enter",
    "tab": "Tab", "space": "Space", "esc": "Esc", "escape": "Esc",
    "backspace": "Backspace", "bs": "Backspace",
    "del": "Delete", "delete": "Delete", "ins": "Insert", "insert": "Insert",
    "home": "Home", "end": "End", "pgup": "PgUp", "pgdn": "PgDn",
    "pageup": "PgUp", "pagedown": "PgDn",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "capslock": "CapsLock", "numlock": "NumLock", "scrolllock": "ScrollLock",
    "printscreen": "PrintScreen", "pause": "Pause", "break": "Pause",
    "apps": "AppsKey", "menu": "AppsKey", "sleep": "Sleep",
    "lbutton": "LButton", "rbutton": "RButton", "mbutton": "MButton",
    "xbutton1": "XButton1", "xbutton2": "XButton2",
    "wheelup": "WheelUp", "wheeldown": "WheelDown",
    "wheelleft": "WheelLeft", "wheelright": "WheelRight",
    "volume_mute": "Volume_Mute", "volume_up": "Volume_Up", "volume_down": "Volume_Down",
    "media_next": "Media_Next", "media_prev": "Media_Prev",
    "media_play_pause": "Media_Play_Pause", "media_stop": "Media_Stop",
    "browser_back": "Browser_Back", "browser_forward": "Browser_Forward",
    "browser_refresh": "Browser_Refresh",
    "comma": ",", "period": ".", "slash": "/", "semicolon": ";",
    "quote": "'", "backslash": "\\", "minus": "-", "equal": "=",
    "lbrace": "{", "rbrace": "}", "lparen": "(", "rparen": ")",
}

# Send 里需要特殊处理的字符
_SEND_SPECIAL = set("^!+#{}")


def key_name(name: str) -> str:
    """Send 用的键名：'enter' -> '{Enter}'，'s' -> 's'。"""
    if not isinstance(name, str) or not name:
        raise AhkError(f"键名必须是非空字符串：{name!r}")
    low = name.strip().lower()
    if low in KEY_NAMES:
        canon = KEY_NAMES[low]
        return canon if len(canon) == 1 else "{" + canon + "}"
    if low[0] == "f" and low[1:].isdigit() and 2 <= len(low) <= 3:
        return "{" + "F" + low[1:] + "}"
    if len(name) == 1:
        return name
    if name.startswith("{") and name.endswith("}"):
        return name
    return "{" + name + "}"


def hk_name(name: str) -> str:
    """热键定义用的键名：不带花括号。'enter' -> 'Enter'，'F1' -> 'F1'。

    AHK 的热键定义（^!s:: ）与 Send 的键序列（Send("{Enter}")）规则不同，
    花括号只属于后者。
    """
    if not isinstance(name, str) or not name:
        raise AhkError(f"键名必须是非空字符串：{name!r}")
    low = name.strip().lower()
    if low in KEY_NAMES:
        return KEY_NAMES[low]
    if low[0] == "f" and low[1:].isdigit() and 2 <= len(low) <= 3:
        return "F" + low[1:]
    if name.startswith("{") and name.endswith("}"):
        return name[1:-1]
    return name


def combo(spec: str) -> str:
    """'ctrl+alt+s' / 'ctrl-alt-s' / '^!s' / '^!enter' -> AHK 热键字符串。

    两种写法都收：
      词形式   ctrl+alt+s / ctrl-alt-enter / win+shift+f1   （推荐，可读）
      原生形式 ^!s / #^F1 / ~^c                            （照抄 AHK 文档时用）
    """
    if not isinstance(spec, str) or not spec.strip():
        raise AhkError(f"热键描述非法：{spec!r}")
    spec = spec.strip()
    if spec.startswith("::"):                 # 完整热字符串定义
        return spec
    if " " in spec:                           # 多键序列 ^a ^b，原样放行
        return spec

    parts = [p for p in re.split(r"[+\-]+", spec) if p]
    if len(parts) > 1 and any(p.lower() in _MODS for p in parts):
        prefix_parts: list[str] = []
        main = None
        for part in parts:
            low = part.lower()
            if low in _MODS:
                mod = _MODS[low]
                if mod not in prefix_parts:
                    prefix_parts.append(mod)
            else:
                main = part
        if main is None:
            raise AhkError(f"热键描述里缺少主键：{spec!r}")
        return "".join(prefix_parts) + hk_name(main)

    # 原生形式：剥掉前缀修饰符，剩下的主键规范化一次
    i = 0
    while i < len(spec) and spec[i] in _PREFIX_CHARS:
        i += 1
    prefix, rest = spec[:i], spec[i:]
    if not rest:
        raise AhkError(f"热键描述里缺少主键：{spec!r}")
    return prefix + hk_name(rest)


def sendable(text: str) -> str:
    """把普通文本转成 Send 能原样发出的字符串（转义修饰符与花括号）。

        发送 "a+b" 字面量时 Send 会把 + 当 Shift，所以这里加 {} 包住。
    """
    out = []
    for ch in text:
        if ch in _SEND_SPECIAL:
            out.append("{" + ch + "}")
        else:
            out.append(ch)
    return "".join(out)


class Keys:
    """热键前缀常量，方便拼热键：Keys.CTRL + "s" == "^s"。"""

    CTRL = "^"
    ALT = "!"
    SHIFT = "+"
    WIN = "#"
    CTRL_ALT = "^!"
    CTRL_SHIFT = "^+"
    ALT_SHIFT = "!+"
    CTRL_WIN = "^#"
    ALT_WIN = "!#"
    ALL = "^!+#"

    ENTER = "{Enter}"
    TAB = "{Tab}"
    SPACE = "Space"
    ESC = "{Esc}"
    BKSP = "{Backspace}"
    DEL = "{Delete}"
    UP = "{Up}"
    DOWN = "{Down}"
    LEFT = "{Left}"
    RIGHT = "{Right}"
    HOME = "{Home}"
    END = "{End}"
    PGUP = "{PgUp}"
    PGDN = "{PgDn}"

    combo = staticmethod(combo)
    name = staticmethod(key_name)
    hk = staticmethod(hk_name)
    sendable = staticmethod(sendable)

    @staticmethod
    def text(text: str) -> str:
        """Send 键序列里的字面文本（= sendable 的别名，读起来更像话）。"""
        return sendable(text)


def hotkey_literal(spec: str) -> str:
    return q(combo(spec))
