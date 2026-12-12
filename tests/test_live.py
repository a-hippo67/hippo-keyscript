"""真跑 AutoHotkey64.exe 的端到端测试。

每条用例都是「用 keyscript 生成脚本 → 交给真解释器跑 → 读回 stdout 比对」，
所以它验证的不是语法，而是生成出来的代码在 AHK 里真的算出对的结果。

跑法： python -m unittest tests.test_live -v
没有装 AHK 的环境会自动 skip。
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from keyscript import A, Expr, F, Script, V, map_  # noqa: E402
from keyscript.runner import find_ahk  # noqa: E402
from keyscript import coverage  # noqa: E402

try:
    AHK = find_ahk()
except FileNotFoundError:
    AHK = None

requires_ahk = unittest.skipIf(AHK is None, "本机没有 AutoHotkey v2")


def run_lines(build, timeout=20) -> list[str]:
    """建脚本 → 执行 → 按行返回 stdout。"""
    s = Script("live")
    build(s)
    return s.execute(exe=AHK, timeout=timeout).raise_for_error().lines()


@requires_ahk
class TestRuntime(unittest.TestCase):
    def test_string_roundtrip(self):
        samples = [
            "plain",
            "中文也要活下来",
            'has "double" quotes',
            "back`tick",
            "tab\there",
            "C:\\Windows\\System32",
            "100% 不是变量",
            "brace { and }",
            "semi ; colon",
        ]
        out = run_lines(lambda s: [s.echo(v) for v in samples])
        self.assertEqual(out, samples)

    def test_numbers_and_math(self):
        def build(s):
            s.echo(1 + 2 * 3)
            s.echo(7 // 2)
            s.set("x", 10)
            s.echo(V("x") * 2)
            s.echo(F.round(3.14159, 2))
            s.echo(F.abs(-9))
            s.echo(F.max(2, 8, 5))
            s.echo(F.mod(10, 3))
        self.assertEqual(run_lines(build),
                         ["7", "3", "20", "3.14", "9", "8", "1"])

    def test_format_and_strings(self):
        def build(s):
            s.echo(F.format("{} + {} = {}", 1, 2, 3))
            s.echo(F.str_len("hello"))
            s.echo(F.sub_str("abcdef", 2, 3))
            s.echo(F.str_upper("abc"))
            s.echo(F.str_replace("a-b-c", "-", "_"))
            s.echo(F.trim("   pad   "))
        self.assertEqual(run_lines(build),
                         ["1 + 2 = 3", "5", "bcd", "ABC", "a_b_c", "pad"])

    def test_regex(self):
        def build(s):
            # RegExMatch 返回匹配起始位置（1 起）
            s.echo(F.regex_match("abc123", r"\d+"))
            s.echo(F.regex_replace("a1b2", r"\d", "#"))
        self.assertEqual(run_lines(build), ["4", "a#b#"])

    def test_array_and_map(self):
        def build(s):
            s.set("arr", [10, 20, 30])
            s.echo(Expr("arr.Length"))
            s.echo(Expr("arr[2]"))
            s.set("m", map_({"a": 1, "b": 2}))
            s.echo(Expr('m["b"]'))
            s.echo(Expr("m.Count"))
        self.assertEqual(run_lines(build), ["3", "20", "2", "2"])

    def test_if_else_chain(self):
        def build(s):
            s.set("n", 7)
            (s.if_(V("n") > 10).echo("big")
               .else_if_(V("n") > 5).echo("mid")
               .else_().echo("small").end())
        self.assertEqual(run_lines(build), ["mid"])

    def test_switch(self):
        def build(s):
            s.set("k", "b")
            (s.switch_(V("k")).case_("a").echo("A").end()
                .case_("b").echo("B").end()
                .default_().echo("?").end())
        self.assertEqual(run_lines(build), ["B"])

    def test_loops(self):
        def build(s):
            s.set("t", 0)
            s.loop(5).set("t", V("t") + Expr("A_Index")).end()
            s.echo(V("t"))
            s.set("acc", "")
            s.loop_parse("p\nq\nr", "\n").set("acc", V("acc").cat(Expr("A_LoopField"))).end()
            s.echo(V("acc"))
            s.set("w", 0)
            s.while_(V("w") < 3).set("w", V("w") + 1).end()
            s.echo(V("w"))
        self.assertEqual(run_lines(build), ["15", "pqr", "3"])

    def test_for_each(self):
        def build(s):
            s.set("arr", [1, 2, 3])
            s.set("sum", 0)
            s.for_each("v", "arr").set("sum", V("sum") + V("v")).end()
            s.echo(V("sum"))
        self.assertEqual(run_lines(build), ["6"])

    def test_function(self):
        def build(s):
            s.func("Add", "a", b=100).return_(V("a") + V("b"))
            s.echo(F.raw("Add(1, 2)"))
            s.echo(F.raw("Add(5)"))
        self.assertEqual(run_lines(build), ["3", "105"])

    def test_variadic(self):
        def build(s):
            (s.func("Total", "nums*")
                .set("t", 0)
                .for_each("n", "nums").set("t", V("t") + V("n")).end()
                .return_(V("t")))
            s.echo(F.raw("Total(1, 2, 3, 4)"))
        self.assertEqual(run_lines(build), ["10"])

    def test_class(self):
        s = Script("live")
        cls = s.class_("Animal")
        # 字段用 _name，避免和属性 Name 大小写不敏感撞车
        cls.ctor("name").set("this._name", V("name"))
        cls.method("Speak").return_(F.format("{} 说你好", Expr("this._name")))
        prop = cls.prop("Name")
        prop.get().return_(Expr("this._name"))
        s.set("pet", F.raw('Animal("旺财")'))
        s.echo(Expr("pet.Speak()"))
        s.echo(Expr("pet.Name"))
        self.assertEqual(s.execute(exe=AHK, timeout=20).raise_for_error().lines(),
                         ["旺财 说你好", "旺财"])

    def test_try_catch(self):
        def build(s):
            (s.try_()
                # throw 放在 if 里，避免「throw 之后不可达」的 AHK 警告
                .if_(True).throw_("boom").end()
                .echo("unreachable-at-runtime")
             .catch_("e")
                .echo(Expr("e.Message"))
             .finally_()
                .echo("done").end())
        self.assertEqual(run_lines(build), ["boom", "done"])

    def test_clipboard_roundtrip(self):
        # 会短暂占用剪贴板，用完恢复
        def build(s):
            s.set("backup", A.Clipboard)
            s.copy("keyscript 测试")
            s.echo(A.Clipboard)
            s.set("A_Clipboard", V("backup"))
        out = run_lines(build)
        self.assertEqual(out, ["keyscript 测试"])

    def test_key_names_generate_valid_hotkeys(self):
        s = Script("live")
        for spec in ("^!s", "ctrl+alt+d", "#F1", "~^c", "*#F2", "F12", "^!enter"):
            s.hotkey(spec).comment(spec)
        r = s.check(exe=AHK)
        self.assertTrue(r.ok, r.stderr)

    def test_gui_syntax(self):
        s = Script("live")
        g = s.gui("测试窗口", "+Resize")
        (g.text("名字").edit("", opts="vName w200")
         .button("OK", on_click=lambda h: h.exit_app())
         .on_close(lambda h: h.exit_app())
         .show("w300"))
        r = s.check(exe=AHK)
        self.assertTrue(r.ok, r.stderr)


@requires_ahk
class TestCoverage(unittest.TestCase):
    def test_showcase_compiles(self):
        """63 项功能 demo 拼成一个脚本，必须零语法错误、零警告。"""
        s = coverage.demo_script()
        r = s.check(exe=AHK)
        self.assertTrue(r.ok, "\n" + r.stderr)
        self.assertNotIn("Warning", r.stderr + r.stdout,
                         "生成的代码不该触发 AHK 警告")
        self.assertGreater(len(s.source().splitlines()), 400)

    def test_every_feature_registered(self):
        self.assertGreaterEqual(len(coverage.FEATURES), 60)
        self.assertGreaterEqual(len(coverage.areas()), 12)
        for f in coverage.FEATURES:
            self.assertTrue(f.area and f.name, f)
            self.assertIsNotNone(f.demo)


if __name__ == "__main__":
    unittest.main(verbosity=2)
