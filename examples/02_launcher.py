"""一个能直接用的东西：热键启动器。

改 PROGRAM_MAP 里那几行就能当自己的启动器使。
运行后：
    Win+Alt+N   记事本
    Win+Alt+C   命令行
    Win+Alt+E   资源管理器
    Win+Alt+T   把当前时间打进去
    Win+Alt+W   关掉当前窗口
    Win+Alt+Q   退出本脚本
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from keyscript import F, Script, V  # noqa: E402

PROGRAM_MAP = {
    "win+alt+n": "notepad.exe",
    "win+alt+c": "cmd.exe",
    "win+alt+e": "explorer.exe",
}


def build() -> Script:
    s = Script("launcher", "热键启动器").requires("v2.0").single_instance()

    for spec, target in PROGRAM_MAP.items():
        (s.hotkey(spec)
            .comment(f"启动 {target}")
            .run(target)
            .tooltip(f"已启动 {target}")
            .sleep(900)
            .tooltip(""))

    # 打时间戳：把当前时间敲进任意输入框
    (s.hotkey("win+alt+t")
        .send_input(F.format_time("yyyy-MM-dd HH:mm:ss"))
        .sleep(100))

    # 关窗口：先确认有活动窗口，再关
    (s.hotkey("win+alt+w")
        .if_(F.win_active("A"))
            .set("title", F.win_get_title("A"))
            .win_close("A")
            .tooltip(V("title").cat(" 已关闭"))
            .sleep(900)
            .tooltip("")
        .end())

    s.hotkey("win+alt+q").exit_app()
    return s


if __name__ == "__main__":
    script = build()
    if "--dry" in sys.argv:
        print(script.source())
        print("语法校验：", script.check())
        raise SystemExit(0)

    path = pathlib.Path(__file__).with_suffix(".ahk")
    script.save(path)
    print(f"已生成 {path}\nWin+Alt+N/C/E 启动程序，Win+Alt+Q 退出。")
    proc = script.start()
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
