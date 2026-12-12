"""GUI 与菜单的链式构建。

    (s.gui("设置", "+Resize")
       .text("名字：")
       .edit("", opts="vName w220")
       .button("确定", opts="Default", on_click=lambda h: h.msgbox("已保存"))
       .show("w280"))
"""
from __future__ import annotations

from .emit import Expr, lit

__all__ = ["GuiBuilder", "Control", "MenuBuilder", "make_handler"]

# 事件名 -> AHK 事件字符串
EVENTS = {
    "click": "Click", "double_click": "DoubleClick", "change": "Change",
    "focus": "Focus", "lose_focus": "LoseFocus", "close": "Close",
    "escape": "Escape", "size": "Size", "context_menu": "ContextMenu",
    "drop": "Drop", "item_check": "ItemCheck", "item_select": "ItemSelect",
    "item_activate": "ItemActivate", "item_expand": "ItemExpand", "col_click": "ColClick",
}


def make_handler(script, fn, params=("*",), name=None, gui=None):
    """把 Python 回调体变成一个具名 AHK 函数，返回函数名。

    回调收到的作用域 h 上额外挂了 hide/show/destroy/submit，
    因为事件里八成要动窗口本身。窗口与控件变量会被自动声明为 global ——
    不声明的话 AHK 会警告「局部变量与全局同名」，而且事件里改不到控件。
    """
    from .emit import Lines
    from .scopes import FuncScope
    name = name or script._auto("ev")
    fs = FuncScope(name, list(params), script)
    script.deferred.append(fs)
    if gui is not None:
        fs.gui = gui
        fs.hide = lambda: gui.hide()
        fs.show = lambda options="": gui.show(options)
        fs.destroy = lambda: gui.destroy()
        fs.submit = lambda: gui.submit()
    fn(fs)
    if gui is not None:
        names = [gui.var] + list(gui.control_vars)
        fs.body.insert(0, Lines("global " + ", ".join(names)))
    return name


class Control:
    """一个控件句柄。"""

    def __init__(self, gui: GuiBuilder, var: str, kind: str):
        self.gui = gui
        self.var = var
        self.kind = kind

    def on(self, event, handler):
        ev = EVENTS.get(event, event)
        hname = make_handler(self.gui.script, handler, gui=self.gui)
        self.gui.script._stmt(f"{self.var}.OnEvent({lit(ev)}, {hname})")
        return self.gui

    def on_click(self, handler):
        return self.on("Click", handler)

    def set(self, value):
        self.gui.script._stmt(f"{self.var}.Value := {lit(value)}")
        return self.gui

    @property
    def target(self) -> str:
        """赋值目标字符串，给 h.set() 用：h.set(box.target, "新值")。

        直接用 box.var 会把控件对象本身覆盖成字符串，别那么干。
        """
        return f"{self.var}.Value"

    @property
    def value(self) -> Expr:
        return Expr(f"{self.var}.Value")

    @property
    def text(self) -> Expr:
        return Expr(f"{self.var}.Text")

    def focus(self):
        return self.gui.script._stmt(f"{self.var}.Focus()") and self.gui

    def enable(self, on=True):
        self.gui.script._stmt(f"{self.var}.Enabled := {1 if on else 0}")
        return self.gui

    def visible(self, on=True):
        self.gui.script._stmt(f"{self.var}.Visible := {1 if on else 0}")
        return self.gui

    def options(self, opts: str):
        self.gui.script._stmt(f"{self.var}.Opt({lit(opts)})")
        return self.gui

    def move(self, x=None, y=None, w=None, h=None):
        args = [lit(-1 if x is None else x), lit(-1 if y is None else y),
                lit(-1 if w is None else w), lit(-1 if h is None else h)]
        self.gui.script._stmt(f"{self.var}.Move({', '.join(args)})")
        return self.gui

    def delete(self):
        self.gui.script._stmt(f"{self.var}.Delete()")
        return self.gui

    def add(self, items, options=""):
        """往 ListView/DropDownList/ListBox 里加项。"""
        self.gui.script._stmt(f"{self.var}.Add({lit(items)}, {lit(options)})")
        return self.gui


class GuiBuilder:
    def __init__(self, script, title="", options="", var=None):
        self.script = script
        self.var = var or script._auto("gui")
        self.title = title
        self._n = 0
        self.control_vars: list[str] = []
        script._stmt(f'{self.var} := Gui({lit(options)}, {lit(title)})')
        self.last: Control | None = None

    # ------------------------------------------------------------ 通用添加
    def add(self, ctl_type: str, text=None, opts="", var=None):
        self._n += 1
        name = var or f"__ks_c{self._n}"
        args = [lit(ctl_type), lit(opts)]
        if text is not None:
            args.append(lit(text))
        self.script._stmt(f"{name} := {self.var}.Add({', '.join(args)})")
        self.control_vars.append(name)
        self.last = Control(self, name, ctl_type)
        return self

    # ------------------------------------------------------------ 常用控件
    def text(self, content="", opts="", var=None):
        return self.add("Text", content, opts, var)

    def edit(self, value="", opts="", var=None):
        return self.add("Edit", value, opts, var)

    def button(self, label="OK", opts="", var=None, on_click=None):
        self.add("Button", label, opts, var)
        if on_click is not None:
            self.last.on_click(on_click)
        return self

    def checkbox(self, label="", opts="", var=None, on_click=None):
        self.add("CheckBox", label, opts, var)
        if on_click is not None:
            self.last.on_click(on_click)
        return self

    def radio(self, label="", opts="", var=None, on_click=None):
        self.add("Radio", label, opts, var)
        if on_click is not None:
            self.last.on_click(on_click)
        return self

    def dropdown(self, items=(), opts="", var=None, on_change=None):
        """items 可以是列表，用 | 连接成 AHK 的选项串。"""
        if isinstance(items, (list, tuple)):
            items = "|".join(str(i) for i in items)
        self.add("DropDownList", items, opts, var)
        if on_change is not None:
            self.last.on("Change", on_change)
        return self

    def listbox(self, items=(), opts="", var=None, on_change=None):
        if isinstance(items, (list, tuple)):
            items = "|".join(str(i) for i in items)
        self.add("ListBox", items, opts, var)
        if on_change is not None:
            self.last.on("Change", on_change)
        return self

    def listview(self, opts="", var=None):
        return self.add("ListView", None, opts, var)

    def treeview(self, opts="", var=None):
        return self.add("TreeView", None, opts, var)

    def picture(self, file="", opts="", var=None):
        return self.add("Picture", file, opts, var)

    def progress(self, opts="", var=None):
        return self.add("Progress", None, opts, var)

    def slider(self, opts="", var=None):
        return self.add("Slider", None, opts, var)

    def groupbox(self, label="", opts="", var=None):
        return self.add("GroupBox", label, opts, var)

    def tab(self, labels=("Tab1",), opts="", var=None):
        if isinstance(labels, (list, tuple)):
            labels = "|".join(str(i) for i in labels)
        return self.add("Tab3", labels, opts, var)

    def link(self, label="", opts="", var=None):
        return self.add("Link", label, opts, var)

    def updown(self, opts="", var=None):
        return self.add("UpDown", None, opts, var)

    def datetime(self, opts="", var=None):
        return self.add("DateTime", None, opts, var)

    def monthcal(self, opts="", var=None):
        return self.add("MonthCal", None, opts, var)

    def statusbar(self, text="", var=None):
        return self.add("StatusBar", text, "", var)

    # ------------------------------------------------------------ 外观 / 行为
    def font(self, size=None, name=None, opts="", bold=False, italic=False, underline=False):
        o = opts
        if size is not None:
            o = f"s{size}" + o
        if bold:
            o += " Bold"
        if italic:
            o += " Italic"
        if underline:
            o += " Underline"
        self.script._stmt(f"{self.var}.SetFont({lit(o)}, {lit('' if name is None else name)})")
        return self

    def color(self, background=None, foreground=None):
        if background is not None:
            self.script._stmt(f"{self.var}.BackColor := {lit(background)}")
        if foreground is not None:
            self.script._stmt(f"{self.var}.SetFont({lit('c' + foreground)})")
        return self

    def option(self, opts: str):
        self.script._stmt(f"{self.var}.Opt({lit(opts)})")
        return self

    def on(self, event, handler):
        ev = EVENTS.get(event, event)
        hname = make_handler(self.script, handler, gui=self)
        self.script._stmt(f"{self.var}.OnEvent({lit(ev)}, {hname})")
        return self

    def on_close(self, handler):
        return self.on("Close", handler)

    def menu_bar(self, menu: "MenuBuilder"):
        self.script._stmt(f"{self.var}.MenuBar := {menu.var}")
        return self

    def show(self, options=""):
        self.script._stmt(f"{self.var}.Show({lit(options)})")
        return self

    def hide(self):
        self.script._stmt(f"{self.var}.Hide()")
        return self

    def destroy(self):
        self.script._stmt(f"{self.var}.Destroy()")
        return self

    def submit(self):
        self.script._stmt(f"{self.var}.Submit()")
        return self

    def flash(self, on=True):
        self.script._stmt(f"{self.var}.Flash({lit('In' if on else 'Out')})")
        return self

    def end(self):
        return self.script


class MenuBuilder:
    def __init__(self, script, name=""):
        self.script = script
        self.var = name or script._auto("menu")
        script._stmt(f"{self.var} := Menu()")

    def item(self, label, handler=None, options="", sub: "MenuBuilder | None" = None):
        args = [lit(label)]
        if sub is not None:
            args.append(sub.var)
            args.append(lit(options))
        else:
            if handler is not None:
                args.append(make_handler(self.script, handler))
            elif options:
                args.append(lit(""))
            if options:
                args.append(lit(options))
        self.script._stmt(f"{self.var}.Add({', '.join(args)})")
        return self

    def sep(self):
        self.script._stmt(f"{self.var}.Add()")
        return self

    def sep_at(self, index: int):
        self.script._stmt(f"{self.var}.Insert({lit(index)}, 0x800)")
        return self

    def check(self, label):
        self.script._stmt(f"{self.var}.Check({lit(label)})")
        return self

    def uncheck(self, label):
        self.script._stmt(f"{self.var}.Uncheck({lit(label)})")
        return self

    def enable(self, label):
        self.script._stmt(f"{self.var}.Enable({lit(label)})")
        return self

    def disable(self, label):
        self.script._stmt(f"{self.var}.Disable({lit(label)})")
        return self

    def rename(self, label, new_label):
        self.script._stmt(f"{self.var}.Rename({lit(label)}, {lit(new_label)})")
        return self

    def delete(self, label):
        self.script._stmt(f"{self.var}.Delete({lit(label)})")
        return self

    def attach_tray(self):
        """挂到托盘：A_TrayMenu.Add("名字", MenuObj)。"""
        self.script._stmt(f'A_TrayMenu.Add({lit(self.var)}, {self.var})')
        return self

    def attach_tray_before(self, label="Exit"):
        self.script._stmt(f"A_TrayMenu.Insert({lit('1&')}, {lit(self.var)}, {self.var})")
        return self

    def end(self):
        return self.script
