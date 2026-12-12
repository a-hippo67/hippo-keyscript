"""表达式侧的两个命名空间：

    F   内置函数       F.str_len(x)      -> StrLen(x)
    A   内置变量       A.ScreenWidth     -> A_ScreenWidth
    V   裸变量引用     V("count")        -> count

F 与 A 都以表达式形式返回 Expr，可以继续参与运算：

    s.set("half", A.ScreenWidth / 2)
    s.if_(F.in_str(A.Clipboard, "error"))
"""
from __future__ import annotations

import re

from .emit import AhkError, Expr, lit

# snake_case -> AHK 拼写有特例的，放这里；其余走自动 PascalCase 转换
_OVERRIDES = {
    "str_len": "StrLen", "sub_str": "SubStr", "in_str": "InStr",
    "str_replace": "StrReplace", "str_split": "StrSplit",
    "str_upper": "StrUpper", "str_lower": "StrLower", "str_title": "StrTitle",
    "str_get": "StrGet", "str_put": "StrPut", "str_ptr": "StrPtr",
    "str_compare": "StrCompare", "str_capacity": "VarSetStrCapacity",
    "l_trim": "LTrim", "r_trim": "RTrim",
    "regex_match": "RegExMatch", "regex_replace": "RegExReplace",
    "is_number": "IsNumber", "is_integer": "IsInteger", "is_float": "IsFloat",
    "is_object": "IsObject", "is_set": "IsSet", "is_alnum": "IsAlnum",
    "is_alpha": "IsAlpha", "is_digit": "IsDigit", "is_space": "IsSpace",
    "is_upper": "IsUpper", "is_lower": "IsLower",
    "has_prop": "HasProp", "has_method": "HasMethod", "get_method": "GetMethod",
    "obj_bind_method": "ObjBindMethod", "obj_get_base": "ObjGetBase",
    "com_object": "ComObject", "com_call": "ComCall", "com_value": "ComValue",
    "dll_call": "DllCall",
    "num_put": "NumPut", "num_get": "NumGet",
    "file_read": "FileRead", "file_exist": "FileExist", "file_open": "FileOpen",
    "file_append": "FileAppend", "file_delete": "FileDelete",
    "file_copy": "FileCopy", "file_move": "FileMove",
    "file_get_size": "FileGetSize", "file_get_time": "FileGetTime",
    "file_get_attrib": "FileGetAttrib", "file_set_attrib": "FileSetAttrib",
    "file_set_time": "FileSetTime", "file_create_dir": "DirCreate",
    "file_select": "FileSelect", "dir_exist": "DirExist",
    "dir_create": "DirCreate", "dir_copy": "DirCopy", "dir_move": "DirMove",
    "dir_delete": "DirDelete",
    "split_path": "SplitPath",
    "ini_read": "IniRead", "ini_write": "IniWrite", "ini_delete": "IniDelete",
    "reg_read": "RegRead", "reg_write": "RegWrite", "reg_delete": "RegDelete",
    "win_exist": "WinExist", "win_active": "WinActive",
    "win_get_title": "WinGetTitle", "win_get_class": "WinGetClass",
    "win_get_text": "WinGetText", "win_get_id": "WinGetID",
    "win_get_pos": "WinGetPos", "win_get_count": "WinGetCount",
    "win_get_list": "WinGetList", "win_get_process": "WinGetProcess",
    "win_wait": "WinWait", "win_wait_active": "WinWaitActive",
    "win_wait_close": "WinWaitClose", "win_activate": "WinActivate",
    "win_close": "WinClose", "win_kill": "WinKill", "win_move": "WinMove",
    "win_minimize": "WinMinimize", "win_maximize": "WinMaximize",
    "win_restore": "WinRestore", "win_hide": "WinHide", "win_show": "WinShow",
    "get_key_state": "GetKeyState", "key_wait": "KeyWait",
    "mouse_get_pos": "MouseGetPos", "mouse_move": "MouseMove",
    "mouse_click": "MouseClick", "mouse_click_drag": "MouseClickDrag",
    "click": "Click", "send": "Send", "send_text": "SendText",
    "send_input": "SendInput", "send_event": "SendEvent", "send_play": "SendPlay",
    "control_send": "ControlSend", "control_click": "ControlClick",
    "control_get_text": "ControlGetText", "control_set_text": "ControlSetText",
    "control_focus": "ControlFocus", "control_get_pos": "ControlGetPos",
    "control_move": "ControlMove", "control_get_focus": "ControlGetFocus",
    "process_exist": "ProcessExist", "process_close": "ProcessClose",
    "process_wait": "ProcessWait", "process_set_priority": "ProcessSetPriority",
    "run": "Run", "run_wait": "RunWait", "run_as": "RunAs",
    "env_get": "EnvGet", "env_set": "EnvSet",
    "format_time": "FormatTime", "date_add": "DateAdd", "date_diff": "DateDiff",
    "clip_wait": "ClipWait", "clipboard_all": "ClipboardAll",
    "sound_play": "SoundPlay", "sound_beep": "SoundBeep",
    "sound_get_volume": "SoundGetVolume", "sound_set_volume": "SoundSetVolume",
    "sound_get_mute": "SoundGetMute", "sound_set_mute": "SoundSetMute",
    "sound_get": "SoundGet", "sound_set": "SoundSet",
    "msg_box": "MsgBox", "input_box": "InputBox", "tool_tip": "ToolTip",
    "tray_tip": "TrayTip", "splash_text": "SplashTextOn",
    "drive_get_type": "DriveGetType", "drive_space_free": "DriveSpaceFree",
    "drive_get_file_system": "DriveGetFileSystem",
    "monitor_get_count": "MonitorGetCount",
    "monitor_get_work_area": "MonitorGetWorkArea",
    "sys_get": "SysGet", "post_message": "PostMessage",
    "send_message": "SendMessage", "on_message": "OnMessage",
    "set_timer": "SetTimer", "hotkey": "Hotkey", "hotstring": "Hotstring",
    "shutdown": "Shutdown", "exit_app": "ExitApp", "reload": "Reload",
    "type": "Type", "get_method": "GetMethod",
    "integer": "Integer", "float": "Float", "string": "String",
    "array": "Array", "map": "Map", "object": "Object",
}


def _to_pascal(name: str) -> str:
    """snake_case -> PascalCase，尽量贴合 AHK 拼写。"""
    return "".join(p[:1].upper() + p[1:] for p in name.split("_"))


def ahk_name(pyname: str) -> str:
    if pyname in _OVERRIDES:
        return _OVERRIDES[pyname]
    if re.match(r"^[A-Za-z_]\w*$", pyname) and pyname[0].isupper():
        return pyname            # 已经是 AHK 原生写法，直接放行
    return _to_pascal(pyname)


class _FuncNS:
    """F 命名空间：任何属性访问都变成一次 AHK 函数调用（返回 Expr）。"""

    __slots__ = ()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        native = ahk_name(name)

        def call(*args, **kwargs):
            if kwargs:
                raise AhkError(
                    f"AHK 函数不支持命名参数：{native}({', '.join(kwargs)})"
                )
            return Expr(f"{native}({', '.join(lit(a) for a in args)})")

        call.__name__ = name
        call.ahk = native
        call.__doc__ = f"{native}() -> Expr"
        return call

    # 少数高频到值得显式写出来的
    @staticmethod
    def call_fn(native: str, *args) -> Expr:
        return Expr(f"{native}({', '.join(lit(a) for a in args)})")

    @staticmethod
    def raw(code: str) -> Expr:
        return Expr(code)

    @staticmethod
    def ternary(cond, a, b) -> Expr:
        return Expr(f"({lit(cond)} ? {lit(a)} : {lit(b)})")


class _VarNS:
    """A 命名空间：A_TitleMatchMode 这类内置变量。"""

    __slots__ = ()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        if name.startswith("A_"):
            return Expr(name)
        return Expr("A_" + name)

    def __getitem__(self, name):
        return Expr("A_" + str(name))


def V(name: str) -> Expr:
    """裸变量引用。用于把变量名塞进表达式：V('count') + 1。"""
    if not isinstance(name, str) or not re.match(r"^[A-Za-z_]\w*$", name):
        raise AhkError(f"非法变量名：{name!r}")
    return Expr(name)


def raw_expr(code: str) -> Expr:
    """逃生口：直接写一段 AHK 表达式。"""
    return Expr(code)


F = _FuncNS()
A = _VarNS()


class Bound:
    """ObjBindMethod 的简写：把方法与对象绑成可调用引用。"""

    @staticmethod
    def method(obj, name: str) -> Expr:
        return Expr(f"ObjBindMethod({lit(obj)}, {lit(name)})")
