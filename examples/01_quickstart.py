"""最小可跑示例：一个热键 + 一个热字符串 + 一条定时器。

    python 01_quickstart.py            # 生成 quickstart.ahk 并常驻运行（按 Ctrl+Alt+H 看效果）
    python 01_quickstart.py --dry      # 只打印生成的源码，不启动

按 Ctrl+Alt+H 弹提示；输入 btw 自动展开；Ctrl+Alt+Q 退出。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from keyscript import F, Script, V, A  # noqa: E402


def build() -> Script:
    s = (Script("quickstart", "keyscript 快速上手")
         .requires("v2.0")
         .single_instance()
         .send_mode("Input")
         .set("hits", 0))

    # 热键：Ctrl+Alt+H
    (s.hotkey("ctrl+alt+h")
        .global_("hits")
        .inc("hits")
        .tooltip(F.format("按了 {} 次，屏幕 {}x{}", V("hits"), A.ScreenWidth, A.ScreenHeight))
        .sleep(1200)
        .tooltip(""))

    # 热字符串：输入 btw 自动变 by the way
    s.hotstring("btw", "by the way", options="*")

    # 定时器：每 30 秒刷新一次托盘提示（只是演示 SetTimer）
    s.timer(lambda t: t.comment("可以在这里做周期性工作"), period=30000)

    # 退出
    s.hotkey("ctrl+alt+q").exit_app()

    return s


if __name__ == "__main__":
    script = build()
    if "--dry" in sys.argv:
        print(script.source())
        print("语法校验：", script.check())
        raise SystemExit(0)

    path = pathlib.Path(__file__).with_suffix(".ahk")
    script.save(path)
    print(f"已生成 {path}")
    print("按 Ctrl+Alt+H 看提示，Ctrl+Alt+Q 退出。")
    proc = script.start()
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
