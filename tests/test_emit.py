"""纯 Python 断言：不碰 AHK，只检查生成的源码文本。

跑法： python -m unittest discover -s tests -p "test_emit.py" -v
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from keyscript import Expr, F, A, V, Script, map_  # noqa: E402
from keyscript.emit import lit, q  # noqa: E402
from keyscript.keys import combo, hk_name, key_name, sendable  # noqa: E402


class TestLiterals(unittest.TestCase):
    def test_string_escape(self):
        self.assertEqual(q("abc"), '"abc"')
        # v2 用反引号转义双引号
        self.assertEqual(q('a"b'), '"a`"b"')
        # 反引号自身双写
        self.assertEqual(q("a`b"), '"a``b"')
        self.assertEqual(q("a\nb"), '"a`nb"')
        self.assertEqual(q("中 文"), '"中 文"')

    def test_lit_types(self):
        self.assertEqual(lit(1), "1")
        self.assertEqual(lit(1.5), "1.5")
        self.assertEqual(lit(True), "true")
        self.assertEqual(lit(False), "false")
        self.assertEqual(lit(None), '""')
        self.assertEqual(lit([1, 2]), "[1, 2]")
        self.assertEqual(lit({"a": 1}), "{a: 1}")
        self.assertEqual(map_({"a": 1}).code, 'Map("a", 1)')

    def test_lit_rejects_bad_key(self):
        with self.assertRaises(Exception):
            lit({"a b": 1})

    def test_expr_math(self):
        e = Expr("A_ScreenWidth") / 2
        self.assertEqual(e.code, "(A_ScreenWidth / 2)")
        self.assertEqual((1 + Expr("x")).code, "(1 + x)")
        self.assertEqual((Expr("a") > 3).code, "(a > 3)")
        self.assertEqual(Expr("a").and_(True, "b").code, '(a && true && "b")')
        self.assertEqual((-Expr("a")).code, "-(a)")
        self.assertEqual((~Expr("a")).code, "!(a)")


class TestKeys(unittest.TestCase):
    def test_native_form_passthrough(self):
        self.assertEqual(combo("^!s"), "^!s")
        self.assertEqual(combo("#c"), "#c")
        self.assertEqual(combo("~^c"), "~^c")
        self.assertEqual(combo("*#F1"), "*#F1")

    def test_word_form(self):
        self.assertEqual(combo("ctrl+alt+s"), "^!s")
        self.assertEqual(combo("ctrl-alt-enter"), "^!Enter")
        self.assertEqual(combo("win+shift+f1"), "#+F1")

    def test_key_name_send_vs_hotkey(self):
        self.assertEqual(key_name("enter"), "{Enter}")
        self.assertEqual(hk_name("enter"), "Enter")
        self.assertEqual(hk_name("F1"), "F1")
        self.assertEqual(hk_name("{Tab}"), "Tab")

    def test_sendable(self):
        self.assertEqual(sendable("a+b"), "a{+}b")
        self.assertEqual(sendable("{x}"), "{{}x{}}")


class TestRender(unittest.TestCase):
    def src(self, build):
        s = Script("t")
        build(s)
        return s.source()

    def test_hotkey_block(self):
        out = self.src(lambda s: s.hotkey("^!s").send("hi"))
        self.assertIn("^!s:: {", out)
        self.assertIn('    Send("hi")', out)

    def test_if_else(self):
        out = self.src(lambda s: s.if_(V("a")).set("b", 1)
                       .else_if_(V("c")).set("b", 2)
                       .else_().set("b", 3).end())
        self.assertIn("if (a) {", out)
        self.assertIn("} else if (c) {", out)
        self.assertIn("} else {", out)

    def test_switch(self):
        out = self.src(lambda s: s.switch_(V("x")).case_(1, 2).set("y", 1).end()
                       .default_().set("y", 0).end())
        self.assertIn("switch x {", out)
        self.assertIn("case 1, 2:", out)
        self.assertIn("default:", out)

    def test_loop_forms(self):
        out = self.src(lambda s: s.loop(5).end().loop().end()
                       .loop_parse("text", "\n").end()
                       .loop_files("*.txt", "F").end())
        self.assertIn("loop 5 {", out)
        self.assertIn("loop {", out)
        self.assertIn('loop Parse, text, "`n" {', out)
        self.assertIn('loop Files, "*.txt", "F" {', out)

    def test_try_chain(self):
        out = self.src(lambda s: s.try_().throw_("x").catch_("e").set("a", 1)
                       .finally_().set("b", 2).end())
        self.assertIn("try {", out)
        self.assertIn("} catch Error as e {", out)
        self.assertIn("} finally {", out)

    def test_func_deferred(self):
        out = self.src(lambda s: s.func("Add", "a", b=2).return_(V("a") + V("b")))
        self.assertIn("Add(a, b := 2) {", out)
        self.assertIn("return (a + b)", out)

    def test_variadic_param(self):
        out = self.src(lambda s: s.func("Sum", "*nums").return_(1))
        self.assertIn("Sum(nums*) {", out)

    def test_class(self):
        s = Script("t")
        c = s.class_("Animal", base="Base")
        c.field("Count", 0)
        c.ctor("name").set("this.name", V("name"))
        c.method("Speak").return_("hi")
        c.prop("Name").get().return_(Expr("this.name"))
        out = s.source()
        self.assertIn("class Animal extends Base {", out)
        self.assertIn("static Count := 0", out)
        self.assertIn("__New(name) {", out)
        self.assertIn("Name {", out)
        self.assertIn("get {", out)

    def test_hotif_not_quoted(self):
        out = self.src(lambda s: s.hotif('WinActive("ahk_exe a.exe")')
                       .hotkey("^s").send("x").end()
                       .hotif())
        self.assertIn('#HotIf WinActive("ahk_exe a.exe")', out)

    def test_hotstring(self):
        out = self.src(lambda s: s.hotstring("btw", "by the way", options="*"))
        self.assertIn(":*:btw::by the way", out)

    def test_gui(self):
        s = Script("t")
        g = s.gui("T", "+Resize")
        g.text("name").edit("", opts="vN").button("OK").show("w200")
        out = s.source()
        self.assertIn('Gui("+Resize", "T")', out)
        self.assertIn('.Add("Text", "", "name")', out)
        self.assertIn('.Show("w200")', out)

    def test_directive_dedup(self):
        s = Script("t")
        s.requires("v2.0").requires("v2.0").single_instance()
        self.assertEqual(s.source().count("#Requires"), 1)
        self.assertEqual(s.source().count("#SingleInstance"), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
