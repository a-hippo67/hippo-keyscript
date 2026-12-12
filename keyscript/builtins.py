"""动作类 AHK 函数的调用表 —— 「一条语句，返回 self 继续链」。

分成组是为了让 coverage.py 能按功能领域统计覆盖面，也方便查。
表达式类函数（有返回值的）在 funcs.F 里，不放这儿。
"""
from __future__ import annotations

ACTION_GROUPS: dict[str, dict[str, str]] = {
    # ---------------------------------------------------------------- 窗口
    "窗口": {
        "win_activate": "WinActivate",
        "win_activate_bottom": "WinActivateBottom",
        "win_close": "WinClose",
        "win_kill": "WinKill",
        "win_wait": "WinWait",
        "win_wait_active": "WinWaitActive",
        "win_wait_not_active": "WinWaitNotActive",
        "win_wait_close": "WinWaitClose",
        "win_move": "WinMove",
        "win_move_bottom": "WinMoveBottom",
        "win_move_top": "WinMoveTop",
        "win_minimize": "WinMinimize",
        "win_maximize": "WinMaximize",
        "win_restore": "WinRestore",
        "win_hide": "WinHide",
        "win_show": "WinShow",
        "win_set": "WinSet",
        "win_set_always_on_top": "WinSetAlwaysOnTop",
        "win_set_bottom": "WinSetBottom",
        "win_set_top": "WinSetTop",
        "win_set_transparent": "WinSetTransparent",
        "win_set_trans_color": "WinSetTransColor",
        "win_set_title": "WinSetTitle",
        "win_set_region": "WinSetRegion",
        "win_set_style": "WinSetStyle",
        "win_set_ex_style": "WinSetExStyle",
        "win_redraw": "WinRedraw",
        "win_minimize_all": "WinMinimizeAll",
        "win_minimize_all_undo": "WinMinimizeAllUndo",
        "group_add": "GroupAdd",
        "group_activate": "GroupActivate",
        "group_deactivate": "GroupDeactivate",
        "group_close_all": "GroupClose",
    },
    # ---------------------------------------------------------------- 控件
    "控件": {
        "control_send": "ControlSend",
        "control_send_text": "ControlSendText",
        "control_click": "ControlClick",
        "control_focus": "ControlFocus",
        "control_move": "ControlMove",
        "control_set_text": "ControlSetText",
        "control_set_checked": "ControlSetChecked",
        "control_set_enabled": "ControlSetEnabled",
        "control_set_visible": "ControlSetVisible",
        "control_choose": "ControlChooseIndex",
        "control_add_item": "ControlAddItem",
        "control_delete_item": "ControlDeleteItem",
        "control_show_dropdown": "ControlShowDropDown",
        "control_hide_dropdown": "ControlHideDropDown",
        "send_message": "SendMessage",
        "post_message": "PostMessage",
        "on_message": "OnMessage",
    },
    # ---------------------------------------------------------------- 进程
    "进程": {
        "process_close": "ProcessClose",
        "process_wait": "ProcessWait",
        "process_wait_close": "ProcessWaitClose",
        "process_set_priority": "ProcessSetPriority",
        "process_suspend": "ProcessSuspend",
        "run_as": "RunAs",
        "shutdown": "Shutdown",
    },
    # ---------------------------------------------------------------- 鼠标键盘
    "鼠标键盘": {
        "send_input": "SendInput",
        "send_event": "SendEvent",
        "send_play": "SendPlay",
        "send_text": "SendText",
        "send_raw": "Send",
        "click": "Click",
        "mouse_move": "MouseMove",
        "mouse_click": "MouseClick",
        "mouse_click_drag": "MouseClickDrag",
        "key_wait": "KeyWait",
        "set_caps_lock_state": "SetCapsLockState",
        "set_num_lock_state": "SetNumLockState",
        "set_scroll_lock_state": "SetScrollLockState",
        "get_key_state": "GetKeyState",
        "install_keybd_hook": "InstallKeybdHook",
        "install_mouse_hook": "InstallMouseHook",
        "block_input": "BlockInput",
        "click_drag": "Click",
        "hotkey": "Hotkey",
        "hotstring": "Hotstring",
    },
    # ---------------------------------------------------------------- 文件
    "文件": {
        "file_append": "FileAppend",
        "file_delete": "FileDelete",
        "file_copy": "FileCopy",
        "file_move": "FileMove",
        "file_create_dir": "DirCreate",
        "file_install": "FileInstall",
        "file_set_attrib": "FileSetAttrib",
        "file_set_time": "FileSetTime",
        "file_encoding": "FileEncoding",
        "dir_copy": "DirCopy",
        "dir_move": "DirMove",
        "dir_delete": "DirDelete",
        "file_recycle": "FileRecycle",
        "file_recycle_empty": "FileRecycleEmpty",
        "download": "Download",
    },
    # ---------------------------------------------------------------- 配置 / 注册表
    "配置": {
        "ini_write": "IniWrite",
        "ini_delete": "IniDelete",
        "reg_write": "RegWrite",
        "reg_delete": "RegDelete",
    },
    # ---------------------------------------------------------------- 环境 / 系统
    "系统": {
        "env_set": "EnvSet",
        "set_working_dir": "SetWorkingDir",
        "sleep": "Sleep",
        "clip_wait": "ClipWait",
        "persistent": "Persistent",
        "exit_app": "ExitApp",
        "reload": "Reload",
        "suspend": "Suspend",
        "pause": "Pause",
        "critical": "Critical",
        "thread": "Thread",
        "edit": "Edit",
        "run_as_user": "RunAs",
        "obj_load": "ObjLoad",
        "register_callback": "RegisterCallback",
    },
    # ---------------------------------------------------------------- 声音 / 显示
    "声音": {
        "sound_play": "SoundPlay",
        "sound_beep": "SoundBeep",
        "sound_get": "SoundGet",
        "sound_set": "SoundSet",
        "sound_get_volume": "SoundGetVolume",
        "sound_set_volume": "SoundSetVolume",
        "sound_get_mute": "SoundGetMute",
        "sound_set_mute": "SoundSetMute",
    },
    "显示": {
        "sys_get": "SysGet",
        "monitor_get_count": "MonitorGetCount",
        "monitor_get_primary": "MonitorGetPrimary",
        "monitor_get_work_area": "MonitorGetWorkArea",
        "menu_get_handle": "MenuGetHandle",
        "splash_text_on": "SplashTextOn",
        "splash_text_off": "SplashTextOff",
    },
    # ---------------------------------------------------------------- 对话框 / 提示
    "提示": {
        "msg_box": "MsgBox",
        "input_box": "InputBox",
        "tool_tip": "ToolTip",
        "tray_tip": "TrayTip",
        "file_select": "FileSelect",
        "dir_select": "DirSelect",
        "set_timer": "SetTimer",
    },
    # ---------------------------------------------------------------- 对象 / COM / 反射
    "对象": {
        "com_call": "ComCall",
        "obj_add_ref": "ObjAddRef",
        "obj_release": "ObjRelease",
        "obj_set_capacity": "ObjSetCapacity",
        "obj_dump": "ObjDump",
        "varset_capacity": "VarSetStrCapacity",
        "menu_set_icon": "MenuSetIcon",
        "load_picture": "LoadPicture",
        "set_ui_handle": "SetUID",
    },
}

ACTION_NAMES: dict[str, str] = {
    py: ahk for group in ACTION_GROUPS.values() for py, ahk in group.items()
}

# 同义写法
ACTION_ALIASES = {
    "activate": "WinActivate",
    "close_win": "WinClose",
    "kill_win": "WinKill",
    "wait_win": "WinWait",
    "wait_win_active": "WinWaitActive",
    "topmost": "WinSetAlwaysOnTop",
    "transparent": "WinSetTransparent",
    "minimize": "WinMinimize",
    "maximize": "WinMaximize",
    "restore": "WinRestore",
    "beep": "SoundBeep",
    "play": "SoundPlay",
    "sleep_ms": "Sleep",
    "delay": "Sleep",
    "write_ini": "IniWrite",
    "read_ini": "IniRead",
}
ACTION_NAMES.update(ACTION_ALIASES)


def all_functions() -> dict[str, str]:
    """py 名 -> AHK 名，去重后的完整清单。"""
    return dict(ACTION_NAMES)
