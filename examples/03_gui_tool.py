"""GUI 小工具：一个能用的文本处理面板。

    python 03_gui_tool.py

窗口里输入文字 → 点按钮 → 结果写回剪贴板并显示在下方。
所有事件回调都是 AHK 函数，没有 Python 运行时依赖，关掉 Python 也能跑。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from keyscript import F, Script, V  # noqa: E402


def build() -> Script:
    s = Script("gui_tool", "文本小工具").requires("v2.0").single_instance()

    g = s.gui("文本小工具", "+Resize")
    g.font(10, "Microsoft YaHei")
    g.text("输入：", opts="w60")
    g.edit("", opts="w320 r4")
    input_box = g.last

    g.text("结果：", opts="w60")
    g.edit("", opts="w320 r4 ReadOnly")
    output_box = g.last

    def upper(h):
        h.set(output_box.target, F.str_upper(input_box.value))
        h.set("A_Clipboard", input_box.value)
        h.tooltip("已转大写并复制")

    def lower(h):
        h.set(output_box.target, F.str_lower(input_box.value))
        h.set("A_Clipboard", input_box.value)
        h.tooltip("已转小写并复制")

    def strip(h):
        h.set(output_box.target, F.trim(input_box.value))
        h.set("A_Clipboard", input_box.value)
        h.tooltip("已去首尾空白并复制")

    def count(h):
        h.set(output_box.target, F.format("{} 个字符", F.str_len(input_box.value)))
        h.tooltip("已统计")

    (g.button("转大写", on_click=upper)
      .button("转小写", on_click=lower)
      .button("去空白", on_click=strip)
      .button("数一数", on_click=count)
      .button("关闭", on_click=lambda h: h.exit_app())
      .on_close(lambda h: h.exit_app())
      .show("w420"))

    return s


if __name__ == "__main__":
    script = build()
    if "--dry" in sys.argv:
        print(script.source())
        print("语法校验：", script.check())
        raise SystemExit(0)

    path = pathlib.Path(__file__).with_suffix(".ahk")
    script.save(path)
    print(f"已生成 {path}，启动中…")
    script.start()
