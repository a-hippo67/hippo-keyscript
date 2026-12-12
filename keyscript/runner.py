"""把生成好的脚本交给 AutoHotkey64.exe 执行，并把结果拿回来。

三条腿：
  check()  在脚本最前面插 ExitApp(0) 跑一遍 —— 只做语法检查，不产生任何副作用
  run()    真跑，捕获 stdout / stderr / 退出码，超时杀进程
  start()  放后台常驻（热键、托盘脚本用）
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["RunResult", "Session", "find_ahk", "AHK_CANDIDATES"]

DEFAULT_AHK = r"D:\developer\AutoHotkey\v2\AutoHotkey64.exe"

AHK_CANDIDATES = [
    os.environ.get("KEYSCRIPT_AHK", ""),
    DEFAULT_AHK,
    r"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe",
    r"C:\Program Files\AutoHotkey\AutoHotkey64.exe",
    r"C:\Program Files\AutoHotkey\v2\AutoHotkey32.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\AutoHotkey\v2\AutoHotkey64.exe"),
]


def find_ahk(explicit: str | None = None) -> str:
    """按「显式指定 → 环境变量 → 常见安装路径 → PATH」的顺序找解释器。"""
    for cand in ([explicit] if explicit else []) + AHK_CANDIDATES:
        if cand and os.path.isfile(cand):
            return cand
    for name in ("AutoHotkey64.exe", "AutoHotkey32.exe", "AutoHotkey.exe"):
        found = shutil.which(name)
        if found:
            return found
    raise FileNotFoundError(
        "找不到 AutoHotkey v2 解释器。请设置环境变量 KEYSCRIPT_AHK，"
        "或给 Session(exe=...) 传入完整路径。"
    )


def _decode(raw: bytes) -> str:
    """AHK 往 stdout 写的编码不一定是 UTF-8（常是系统 ANSI 代码页）。

    依次尝试 UTF-8 → GBK → 宽松 UTF-8，保证中文能正确落回 Python 字符串。
    """
    if not raw:
        return ""
    for enc in ("utf-8", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


@dataclass
class RunResult:
    ok: bool
    exit_code: int | None
    stdout: str
    stderr: str
    source: str = ""
    path: str | None = None
    timed_out: bool = False
    duration: float = 0.0
    extra: dict = field(default_factory=dict)

    def __bool__(self):
        return self.ok

    @property
    def output(self) -> str:
        return self.stdout

    def lines(self) -> list[str]:
        return [l for l in self.stdout.splitlines() if l.strip()]

    def raise_for_error(self):
        if not self.ok:
            if self.timed_out:
                raise RuntimeError(
                    "超时：脚本没在限时内退出。两种常见原因——\n"
                    "  1) 脚本本来就要常驻（有热键/定时器/GUI），这是正常的，改用 start()\n"
                    f"  2) 运行时出错弹了模态框（对话框在等你点确定），已捕获的输出：\n{self.stdout or '(空)'}"
                )
            head = "语法错误" if self.exit_code == 2 else f"退出码 {self.exit_code}"
            raise RuntimeError(f"{head}:\n{self.stderr or self.stdout}")
        return self

    def __repr__(self):
        state = "ok" if self.ok else ("timeout" if self.timed_out else "fail")
        return (f"<RunResult {state} exit={self.exit_code} "
                f"out={len(self.stdout)}B err={len(self.stderr)}B>")


class Session:
    """一个脚本 + 一个解释器 + 一个临时工作目录。"""

    def __init__(self, script, exe: str | None = None, workdir: str | None = None,
                 keep_files: bool = False):
        self.script = script
        self.exe = find_ahk(exe)
        self.workdir = workdir
        self.keep_files = keep_files
        self._tmp: tempfile.TemporaryDirectory | None = None
        self.last_result: RunResult | None = None

    # ------------------------------------------------------------ 目录
    def _dir(self) -> Path:
        if self.workdir:
            Path(self.workdir).mkdir(parents=True, exist_ok=True)
            return Path(self.workdir)
        if self._tmp is None:
            self._tmp = tempfile.TemporaryDirectory(prefix="keyscript_")
        return Path(self._tmp.name)

    def close(self):
        if self._tmp is not None and not self.keep_files:
            self._tmp.cleanup()
            self._tmp = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # ------------------------------------------------------------ 落盘
    def write(self, name: str = "main.ahk", source: str | None = None) -> Path:
        src = self.script.source() if source is None else source
        path = self._dir() / name
        # BOM 保证 AHK 按 UTF-8 解析，中文注释不会乱码
        path.write_text(src, encoding="utf-8-sig")
        return path

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.script.source(), encoding="utf-8-sig")
        return p

    # ------------------------------------------------------------ 执行
    def _spawn(self, args, timeout, cwd):
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                args, capture_output=True, timeout=timeout, cwd=str(cwd),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired as exc:
            return None, _decode(exc.stdout), _decode(exc.stderr), True, \
                time.perf_counter() - started
        return proc, _decode(proc.stdout), _decode(proc.stderr), False, \
            time.perf_counter() - started

    def check(self, timeout: float = 20.0) -> RunResult:
        """纯语法校验：脚本第一行插 ExitApp(0)，跑完立即退出，不执行任何动作。

        顶上还要压一条 #Warn All, StdOut —— AHK 的警告默认走 MsgBox，
        一个警告就能把进程挂在那里等人点确定，校验场景绝不能这样。
        """
        source = self.script.source()
        probe = "#Warn All, StdOut\nExitApp(0)\n" + source
        # 文件名必须唯一：AHK 的 #SingleInstance 按脚本标题（=文件名）判重，
        # 两个都叫 check.ahk 的实例会互相干扰，表现为莫名挂住。
        path = self.write(f"check_{uuid.uuid4().hex[:8]}.ahk", probe)
        proc, out, err, timed_out, dur = self._spawn(
            [self.exe, "/ErrorStdOut", str(path)], timeout, path.parent)
        code = None if proc is None else proc.returncode
        # AHK 语法错误统一 exit 2，错误文本走 stderr
        ok = (not timed_out) and code == 0
        result = RunResult(ok=ok, exit_code=code, stdout=out, stderr=err,
                           source=probe, path=str(path), timed_out=timed_out,
                           duration=dur)
        self.last_result = result
        return result

    def run(self, timeout: float = 10.0, name: str | None = None,
            guard: bool = True) -> RunResult:
        """真跑一遍。

        guard=True 时在头部压一条 #Warn All, StdOut：警告改成写到 stdout，
        否则 AHK 会弹 MsgBox 把进程挂住。用户自己写过 #Warn 的，以后者为准。
        """
        source = ("#Warn All, StdOut\n" + self.script.source()) if guard \
            else self.script.source()
        path = self.write(name or f"run_{uuid.uuid4().hex[:8]}.ahk", source)
        proc, out, err, timed_out, dur = self._spawn(
            [self.exe, "/ErrorStdOut", str(path)], timeout, path.parent)
        code = None if proc is None else proc.returncode
        ok = (not timed_out) and code == 0
        result = RunResult(ok=ok, exit_code=code, stdout=out, stderr=err,
                           source=source, path=str(path), timed_out=timed_out,
                           duration=dur)
        self.last_result = result
        return result

    def run_text(self, timeout: float = 10.0) -> str:
        """跑一遍，直接返回 stdout（出错抛异常）。"""
        return self.run(timeout=timeout).raise_for_error().stdout

    def start(self, name: str = "daemon.ahk") -> subprocess.Popen:
        """后台常驻：热键 / 托盘脚本用它。调用方负责 terminate()。"""
        path = self.write(name)
        return subprocess.Popen(
            [self.exe, "/ErrorStdOut", str(path)],
            cwd=str(path.parent),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
