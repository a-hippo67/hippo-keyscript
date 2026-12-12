"""AHK v2 功能地图 —— 每个领域一条可运行的链式示例。

这份表有两个用途：
  1. demo_script() 拼成一个覆盖全部功能面的脚本，用来验证生成器没有漏掉什么
  2. report() 输出 markdown 表格，直接当文档的「支持矩阵」

每条 Feature 的 demo 只加语句不执行，所以整份脚本可以用
Session.check() 做纯语法校验（ExitApp 打头，跑完即退，零副作用）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .core import Script
from .emit import Expr, map_
from .funcs import A, F, V

__all__ = ["Feature", "FEATURES", "feature", "demo_script", "report", "areas"]


@dataclass(frozen=True)
class Feature:
    area: str
    name: str
    api: str
    demo: Callable[[Script], None]


FEATURES: list[Feature] = []


def feature(area: str, name: str, api: str = ""):
    def deco(fn):
        FEATURES.append(Feature(area, name, api or (fn.__doc__ or "").strip(), fn))
        return fn
    return deco


def areas() -> list[str]:
    seen: list[str] = []
    for f in FEATURES:
        if f.area not in seen:
            seen.append(f.area)
    return seen


# =============================================================== 脚本结构


@feature("脚本", "编译期指令", "requires / single_instance / no_tray_icon / warn / max_threads")
def _(s: Script):
    (s.requires("v2.0")
      .single_instance("Force")
      .no_tray_icon()
      .max_threads(per_hotkey=1, buffer=False)
      .use_hook())


@feature("脚本", "全局设置", "send_mode / set_key_delay / coord_mode / title_match / persistent")
def _(s: Script):
    (s.send_mode("Input")
      .set_key_delay(10, 10)
      .coord_mode("Mouse", "Screen")
      .title_match(2)
      .persistent(True))


@feature("脚本", "变量与赋值", "set / inc / set_expr / unset_")
def _(s: Script):
    (s.set("counter", 0)
      .inc("counter")
      .inc("counter", 5)
      .set("label", "总计")
      .set_expr("label", ".=", "：")
      .set("nothing", None)
      .unset_("nothing"))


@feature("脚本", "数组 / Map / 对象", "set([...]) / map_() / {..}")
def _(s: Script):
    (s.set("arr", [1, 2, 3, "four"])
      .set("empty_arr", [])
      .set("mapping", map_({"a": 1, "b": 2, 3: "three"}))
      .set("record", {"name": "张三", "age": 20})
      .set("first", Expr("arr[1]"))
      .set("len", Expr("arr.Length")))


@feature("脚本", "常量与内置变量", "A.Now / A.ScreenWidth / F.raw")
def _(s: Script):
    (s.set("now", A.Now)
      .set("screen", A.ScreenWidth.cat("x", A.ScreenHeight))
      .set("ver", A.AhkVersion)
      .set("clip", A.Clipboard)
      .set("temp", F.raw("A_Temp")))


# =============================================================== 类型 / 运算


@feature("运算", "字符串", "F.str_len / sub_str / in_str / str_replace / format / trim")
def _(s: Script):
    (s.set("nameLen", F.str_len("hello"))
      .set("head", F.sub_str("hello world", 1, 5))
      .set("pos", F.in_str("hello world", "world"))
      .set("fixed", F.str_replace("a-b-c", "-", "+"))
      .set("loud", F.str_upper("quiet"))
      .set("msg", F.format("{} 有 {} 个字符", "hi", 2))
      .set("clean", F.trim("  padded  "))
      .set("parts", F.str_split("a,b,c", ",")))


@feature("运算", "正则", "F.regex_match / regex_replace")
def _(s: Script):
    (s.if_(F.regex_match("a1b2", r"\d+"))
        .set("digits", F.regex_replace("a1b2c3", r"\D", ""))
      .end())


@feature("运算", "数学", "F.abs / round / max / min / mod / random / sqrt")
def _(s: Script):
    (s.set("a", F.abs(-7))
      .set("b", F.round(3.14159, 2))
      .set("c", F.max(3, 9, 2))
      .set("d", F.min(3, 9, 2))
      .set("e", F.mod(10, 3))
      .set("f", F.random(1, 100))
      .set("g", F.sqrt(16))
      .set("h", F.floor(2.9))
      .set("i", F.ceil(2.1)))


@feature("运算", "类型判断", "F.is_number / is_integer / is_object / type")
def _(s: Script):
    (s.if_(F.is_number("42").and_(F.is_integer(42)))
        .set("kind", F.type("abc"))
      .end()
      .if_(F.is_object([1, 2]))
        .set("isobj", True)
      .end())


@feature("运算", "三元与逻辑", "F.ternary / Expr.and_ / or_")
def _(s: Script):
    (s.set("state", F.ternary(A.ScreenWidth > 1000, "宽屏", "窄屏"))
      .if_(V("state").and_(F.in_str("宽屏", "宽")).or_(False))
        .set("wide", True)
      .end())


# =============================================================== 流程控制


@feature("流程", "if / else if / else", "if_ / else_if_ / else_")
def _(s: Script):
    (s.if_(V("a") > 10)
        .set("grade", "大")
      .else_if_(V("a") > 5)
        .set("grade", "中")
      .else_()
        .set("grade", "小")
      .end())


@feature("流程", "switch / case", "switch_ / case_ / default_")
def _(s: Script):
    (s.switch_(V("grade"))
        .case_("大", "中")
            .set("hint", "够用")
        .end()
        .case_("小")
            .set("hint", "偏小")
        .end()
        .default_()
            .set("hint", "未知")
        .end())


@feature("流程", "计数循环", "loop(n) / break_ / continue_")
def _(s: Script):
    (s.loop(10)
        .if_(Expr("A_Index") > 8)
            .break_()
        .end()
        .if_(F.mod(Expr("A_Index"), 2) == 0)
            .continue_()
        .end()
        .inc("counter")
      .end())


@feature("流程", "无限循环", "loop()")
def _(s: Script):
    (s.set("done", False)
      .loop()
        .if_(V("done"))
            .break_()
        .end()
        .sleep(100)
      .end())


@feature("流程", "while", "while_")
def _(s: Script):
    s.set("i", 0)
    s.while_(V("i") < 5).inc("i").end()


@feature("流程", "按行解析文本", "loop_parse")
def _(s: Script):
    (s.set("text", "a\nb\nc")
      .loop_parse("text", "\n")
        .set("line", Expr("A_LoopField"))
        .if_(Expr("A_LoopField") == "")
            .continue_()
        .end()
      .end())


@feature("流程", "遍历数组与 Map", "for_each / for_pairs")
def _(s: Script):
    (s.for_each("item", "arr")
        .set("last", V("item"))
      .end()
      .for_pairs("k", "v", "mapping")
        .set("pairs", Expr('pairs . k . "=" . v'))
      .end())


@feature("流程", "遍历文件", "loop_files")
def _(s: Script):
    s.loop_files("*.ahk", "F").set("hit", Expr("A_LoopFileName")).end()


@feature("流程", "裸块与多级跳出", "block / break_(n)")
def _(s: Script):
    s.block().set("scoped", 1).end()
    s.loop(3).loop(3).break_(2).end().end()


# =============================================================== 函数 / 类


@feature("函数", "定义与调用", "func / return_ / 默认参数")
def _(s: Script):
    (s.func("Greet", "name", greeting="Hello")
        .return_(F.format("{}, {}!", V("greeting"), V("name")))
      .end()
      .call_ahk("Greet", "世界")
      .set("greeted", F.raw('Greet("直接当表达式用")')))


@feature("函数", "局部与静态变量", "local_ / static_ / global_")
def _(s: Script):
    (s.func("Tally")
        .static_("calls", 0)
        .inc("calls")
        .global_("counter")
        .return_(V("calls"))
      .end())


@feature("函数", "变参", "func('F', '*args')")
def _(s: Script):
    (s.func("Sum", "*nums")
        .set("total", 0)
        .for_each("n", "nums")
            .inc("total", V("n"))
        .end()
        .return_(V("total"))
      .end())


@feature("函数", "类 / 构造 / 方法 / 属性", "class_ / ctor / method / prop / field")
def _(s: Script):
    cls = s.class_("Animal")
    cls.field("Created", 0)
    # 字段名用 _name：AHK 标识符大小写不敏感，this.name 会撞上属性 Name
    (cls.ctor("name")
        .set("this._name", V("name"))
        .set("Animal.Created", Expr("Animal.Created") + 1))
    (cls.method("Speak")
        .return_(F.format("{} 叫了一声", Expr("this._name"))))
    prop = cls.prop("Name")
    prop.get().return_(Expr("this._name"))
    prop.set_().set("this._name", Expr("value"))
    s.set("pet", F.raw('Animal("旺财")'))
    s.set("noise", Expr("pet.Speak()"))


@feature("函数", "继承", "class_(name, base)")
def _(s: Script):
    cls = s.class_("Dog", base="Animal")
    (cls.method("Fetch")
        .return_("叼回来了"))


# =============================================================== 异常


@feature("异常", "try / catch / finally / throw", "try_ / catch_ / finally_ / throw_")
def _(s: Script):
    (s.try_()
        # throw 包在 if 里，否则 AHK 会警告「throw 之后的代码不可达」
        .if_(V("a") == "")
            .throw_("参数为空")
        .end()
        .run("notepad.exe")
      .catch_("err")
        .msgbox(F.format("出错：{}", V("err").attr("Message")))
      .finally_()
        .set("attempted", True)
      .end())


# =============================================================== 热键 / 热字符串 / 定时器


@feature("热键", "基本热键", "hotkey")
def _(s: Script):
    (s.hotkey("^!s")
        .send("Hello")
        .sleep(100)
        .send("^s"))


@feature("热键", "热键前缀修饰符", "hotkey('*#F1') / options")
def _(s: Script):
    (s.hotkey("#F1", options="*")
        .comment("通配 + Win + F1")
        .tooltip("按下了"))
    (s.hotkey("~^c")
        .comment("~ 不吞掉原键")
        .set("copied", A.Clipboard))


@feature("热键", "#HotIf 上下文", "hotif")
def _(s: Script):
    (s.hotif('WinActive("ahk_exe notepad.exe")')
        .hotkey("^s")
            .send("^s")
            .tooltip("记事本保存")
        .end()
      .hotif())
    (s.hotif('WinExist("ahk_class Notepad")')
        .hotkey("^!n")
            .msgbox("记事本在这里"))
    s.hotif()


@feature("热键", "热字符串（文本替换）", "hotstring(replacement=...)")
def _(s: Script):
    (s.hotstring("btw", "by the way", options="*")
      .hotstring("sig", "—— Hippo")
      .hotstring("omw", "on my way", options="*C"))


@feature("热键", "热字符串（代码响应）", "hotstring(code=True)")
def _(s: Script):
    (s.hotstring("dt", code=True, options="*")
        .send_input(F.format_time("yyyy-MM-dd HH:mm"))
        .return_())


@feature("热键", "定时器", "timer(period, once)")
def _(s: Script):
    (s.timer(lambda t: t.tooltip(F.format("第 {} 秒", F.raw("A_TickCount // 1000"))),
             period=1000)
      .timer(lambda t: t.set("boot", True), period=800, once=True))


@feature("热键", "热键开关", "suspend / pause / reload")
def _(s: Script):
    (s.hotkey("#F12")
        .suspend(True)
        .tray_tip("热键已暂停"))
    (s.hotkey("#F11")
        .reload())


# =============================================================== 输入


@feature("输入", "Send 系列", "send / type / send_literal")
def _(s: Script):
    (s.send("^a")
      .send("{Delete}")
      .send("第一行`n第二行")
      .type("原样输入，{花括号} 也照发")
      .send_literal("a+b#c^d!e")
      .send("文字", mode="input")
      .send("文字", mode="event")
      .send("文字", mode="play"))


@feature("输入", "鼠标", "mouse_move / mouse_click / click")
def _(s: Script):
    (s.mouse_move(100, 200, speed=10)
      .mouse_click("Left", 100, 200, 1)
      .click(options="Right")
      .click(500, 400))


@feature("输入", "按键等待与状态", "key_wait / F.get_key_state")
def _(s: Script):
    (s.send("{Ctrl down}")
      .key_wait("ctrl")
      .if_(F.get_key_state("CapsLock", "T"))
        .tooltip("大写锁定开着")
      .end())


# =============================================================== 窗口 / 控件


@feature("窗口", "激活与等待", "win_activate / win_wait / win_wait_active")
def _(s: Script):
    (s.win_wait("ahk_exe notepad.exe", "", 3)
      .win_activate("ahk_exe notepad.exe")
      .win_wait_active("ahk_exe notepad.exe", "", 3))


@feature("窗口", "关闭 / 移动 / 置顶 / 透明", "win_close / win_move / win_set_always_on_top / win_set_transparent")
def _(s: Script):
    (s.win_move(0, 0, 800, 600, "ahk_exe notepad.exe")
      .win_set_always_on_top(1, "ahk_exe notepad.exe")
      .win_set_transparent(200, "ahk_exe notepad.exe")
      .win_minimize("ahk_exe notepad.exe")
      .win_restore("ahk_exe notepad.exe"))


@feature("窗口", "窗口信息查询", "F.win_exist / win_get_title / win_get_pos")
def _(s: Script):
    (s.if_(F.win_exist("ahk_exe notepad.exe"))
        .set("title", F.win_get_title("ahk_exe notepad.exe"))
        .set("hwnd", F.win_get_id("ahk_exe notepad.exe"))
      .end())


@feature("控件", "控件文本与点击", "control_get_text / control_set_text / control_click")
def _(s: Script):
    (s.control_set_text("新内容", "Edit1", "ahk_exe notepad.exe")
      .set("old", F.control_get_text("Edit1", "ahk_exe notepad.exe"))
      .control_click("Button1", "ahk_exe notepad.exe"))


@feature("控件", "窗口消息", "send_message / post_message")
def _(s: Script):
    (s.post_message(0x0010, 0, 0, "", "ahk_exe notepad.exe")
      .send_message(0x000C, 0, "WM_SETTEXT 的载荷", "Edit1", "ahk_exe notepad.exe"))


# =============================================================== 进程 / 系统


@feature("进程", "运行程序", "run / run_wait")
def _(s: Script):
    (s.run("notepad.exe")
      .run("cmd.exe", args="/c echo hi", options="Hide")
      .run_wait("cmd.exe", args="/c pause"))


@feature("进程", "进程查询与控制", "F.process_exist / process_close")
def _(s: Script):
    (s.if_(F.process_exist("notepad.exe"))
        .process_close("notepad.exe")
      .end()
      .set("pid", F.process_exist("explorer.exe")))


@feature("系统", "环境变量", "F.env_get / env_set")
def _(s: Script):
    (s.set("tmp", F.env_get("TEMP"))
      .env_set("MY_VAR", "hello")
      .set("path", F.env_get("PATH")))


@feature("系统", "屏幕与显示器", "A.ScreenWidth / F.sys_get / F.monitor_get_count")
def _(s: Script):
    (s.set("w", A.ScreenWidth)
      .set("h", A.ScreenHeight)
      .set("monitors", F.monitor_get_count())
      .set("dpi", F.sys_get(90)))


@feature("系统", "声音", "sound_beep / sound_set_volume / F.sound_get_volume")
def _(s: Script):
    (s.beep(800, 200)
      .sound_set_volume(50)
      .set("vol", F.sound_get_volume())
      .sound_set_mute(False))


@feature("系统", "时间与日期", "F.format_time / date_add / date_diff")
def _(s: Script):
    (s.set("stamp", F.format_time("yyyy-MM-dd HH:mm:ss"))
      .set("tomorrow", F.date_add(A.Now, 1, "Days"))
      .set("days", F.date_diff(A.Now, F.date_add(A.Now, 7, "Days"), "Days")))


@feature("系统", "剪贴板", "A.Clipboard / copy / clipboard_wait")
def _(s: Script):
    (s.copy("写进剪贴板")
      .clipboard_wait(1)
      .set("got", A.Clipboard)
      .clipboard_clear())


# =============================================================== 文件 / 配置


@feature("文件", "读写与判断", "F.file_read / file_append / F.file_exist")
def _(s: Script):
    (s.set("exists", F.file_exist("C:\\Windows\\win.ini"))
      .if_(V("exists"))
        .set("content", F.file_read("C:\\Windows\\win.ini"))
        .file_append("追加一行`n", "C:\\Temp\\ks_demo.log")
      .end())


@feature("文件", "路径拆分与目录", "F.split_path / file_create_dir / dir_delete")
def _(s: Script):
    (s.file_create_dir("C:\\Temp\\ks_demo")
      .call_ahk("SplitPath", "C:\\Temp\\ks_demo\\a.txt", "&name", "&dir", "&ext")
      .dir_delete("C:\\Temp\\ks_demo"))


@feature("文件", "INI", "F.ini_read / ini_write / ini_delete")
def _(s: Script):
    (s.ini_write("hello", "C:\\Temp\\ks.ini", "Demo", "Key")
      .set("v", F.ini_read("C:\\Temp\\ks.ini", "Demo", "Key", "默认值")))


@feature("文件", "注册表", "F.reg_read / reg_write / reg_delete")
def _(s: Script):
    (s.set("home", F.reg_read("HKCU\\Environment", "Path"))
      .reg_write("demo", "HKCU\\Software\\keyscript", "Flag"))


# =============================================================== 提示


@feature("提示", "消息框与输入框", "msgbox / input_box / F.msg_box")
def _(s: Script):
    (s.msgbox("你好", title="提示", options="OK Iconi")
      .input_box("请输入名字", title="输入", default="张三")
      .set("answer", F.raw('InputBox("再来一次", "输入")')))


@feature("提示", "气泡与工具提示", "tooltip / tray_tip / splash")
def _(s: Script):
    (s.tooltip("鼠标位置提示", 100, 100, 2)
      .sleep(500)
      .tooltip("")
      .tray_tip("托盘气泡", "标题")
      .splash("启动画面")
      .sleep(300)
      .splash_off())


# =============================================================== GUI / 菜单


@feature("GUI", "窗口与控件", "gui / text / edit / button / show")
def _(s: Script):
    g = s.gui("keyscript 演示", "+Resize")
    g.font(10, "Microsoft YaHei")
    g.text("名字：")
    g.edit("", opts="w220")
    name_box = g.last                     # 记住控件，事件里直接读它的值
    (g.checkbox("记住我", opts="checked")
      .dropdown(["选项 A", "选项 B"], opts="Choose1")
      .button("确定", opts="Default",
              on_click=lambda h: h.msgbox(F.format("你好，{}", name_box.value)))
      .button("取消", on_click=lambda h: h.exit_app())
      .on_close(lambda h: h.exit_app())
      .show("w320 h240"))


@feature("GUI", "更多控件", "listview / treeview / progress / slider / tab")
def _(s: Script):
    g = s.gui("控件大全")
    (g.groupbox("分组")
      .radio("单选一", opts="Checked")
      .radio("单选二")
      .progress(opts="w200 Range0-100")
      .slider(opts="w200 Range0-100 AltSubmit")
      .listbox(["甲", "乙", "丙"])
      .listview("w300 h100")
      .tab(["页一", "页二"])
      .link('<a href="https://www.autohotkey.com">官网</a>')
      .updown(opts="Range1-10")
      .datetime(opts="")
      .show("w340"))


@feature("GUI", "控件事件与取值", "Control.on / Control.value / on_close")
def _(s: Script):
    g = s.gui("事件")
    g.edit("初始", opts="w200")
    field = g.last
    g.text("", opts="w200")
    echo_box = g.last
    # 事件体里读一个控件的值、写另一个控件的值：全程走控件对象，不碰全局变量
    g.button("提交", on_click=lambda h: h.set(echo_box.target, field.value))
    g.on("Escape", lambda h: h.hide())
    g.show()


@feature("菜单", "托盘菜单", "menu / item / sep / attach_tray")
def _(s: Script):
    m = s.menu("trayMenu")
    (m.item("打开记事本", lambda h: h.run("notepad.exe"))
      .sep()
      .item("退出", lambda h: h.exit_app()))


@feature("菜单", "窗口菜单栏", "menu / attach via gui.menu_bar")
def _(s: Script):
    bar = s.menu("barMenu")
    (bar.item("文件")
        .item("新建", lambda h: h.msgbox("新建"))
        .item("打开", lambda h: h.msgbox("打开")))
    g = s.gui("带菜单", "")
    g.text("窗口菜单栏在标题下")
    g.menu_bar(bar)
    g.show("w300")


# =============================================================== 底层


@feature("底层", "COM 对象", "F.com_object / eval_stmt")
def _(s: Script):
    (s.set("shell", F.com_object("Shell.Application"))
      .set("wmi", F.com_object("WScript.Shell"))
      .comment("COM 方法调用：")
      .set("result", Expr('wmi.Exec("cmd /c echo hi").StdOut.ReadAll()')))


@feature("底层", "DllCall", "F.dll_call")
def _(s: Script):
    (s.set("ticks", F.dll_call("GetTickCount"))
      .set("cursor", F.dll_call("GetCursorPos", "Ptr", F.raw("buf := Buffer(8, 0)"))))


@feature("底层", "对象枚举与方法引用", "ObjBindMethod / for_pairs")
def _(s: Script):
    (s.for_pairs("k", "v", "record")
        .comment("遍历对象属性")
      .end()
      .set("bound", F.obj_bind_method(Expr("pet"), "Speak")))


@feature("底层", "线程与临界区", "critical / thread / max_threads")
def _(s: Script):
    (s.critical(True)
      .comment("临界区内不会被其他线程打断")
      .critical(False))


@feature("底层", "退出钩子与错误处理", "on_exit / on_error")
def _(s: Script):
    (s.on_exit()
        .comment("退出前保存状态")
        .set("saved", True))
    (s.on_error()
        .comment("未捕获异常")
        .set("lastError", Expr("err.Message")))


# =============================================================== 汇总


def demo_script(title: str = "AutoHotkey 功能全景") -> Script:
    s = Script("showcase", title)
    s.requires("v2.0")
    last_area = None
    for f in FEATURES:
        if f.area != last_area:
            s.comment("=" * 60).comment(f" {f.area} ").comment("=" * 60)
            last_area = f.area
        s.comment(f"- {f.name}" + (f"  [{f.api}]" if f.api else ""))
        f.demo(s)
        s.blank()
    return s


def report() -> str:
    lines = ["| 领域 | 能力 | keyscript 入口 |", "| --- | --- | --- |"]
    for f in FEATURES:
        api = f.api.replace("|", "\\|")
        lines.append(f"| {f.area} | {f.name} | `{api}` |")
    return "\n".join(lines)


def summary() -> str:
    counts: dict[str, int] = {}
    for f in FEATURES:
        counts[f.area] = counts.get(f.area, 0) + 1
    total = len(FEATURES)
    parts = "、".join(f"{a} {n}" for a, n in counts.items())
    return f"共 {total} 项 / {len(counts)} 个领域（{parts}）"
