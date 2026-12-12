"""生成「AHK 功能全景」脚本 —— 63 项能力一次性摊开。

    python 04_showcase.py            生成 showcase.ahk（约 600 行）
    python 04_showcase.py --report   打印能力矩阵（markdown 表格）

这份 .ahk 不要整体运行（里面会弹窗、动窗口、改注册表），它的用途是
当参考手册读：想看某个功能怎么写，直接在生成结果里搜对应的中文小节名。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from keyscript import coverage  # noqa: E402


def main() -> int:
    if "--report" in sys.argv:
        print(coverage.summary())
        print()
        print(coverage.report())
        return 0

    script = coverage.demo_script()
    out = pathlib.Path(__file__).with_suffix(".ahk")
    script.save(out)
    lines = len(script.source().splitlines())
    print(f"{coverage.summary()}")
    print(f"已生成 {out}（{lines} 行）")

    result = script.check()
    if result.ok:
        print("语法校验：通过（零错误、零警告）")
    else:
        print("语法校验：失败")
        print(result.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
