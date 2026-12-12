# keyscript

用 Python 的链式对象，写 AutoHotkey v2。

前端只负责「描述」，后端还是货真价实的 AutoHotkey：生成的 `.ahk` 交给
`AutoHotkey64.exe` 执行，热键、GUI、COM、DllCall 全是原生速度与原生能力。
不模拟键盘、不注入进程、不依赖 pywin32。

```
Python 链式描述  →  AHK v2 源码  →  AutoHotkey64.exe
```

## 前置

- Python 3.10+（零第三方依赖，纯标准库）
- AutoHotkey **v2**（本机路径：`D:\developer\AutoHotkey\v2\AutoHotkey64.exe`）

解释器按 `KEYSCRIPT_AHK` 环境变量 → 常见安装路径 → `PATH` 的顺序找，也可以显式传。

## 30 秒

```python
from keyscript import Script, Keys, F, A, V

s = (Script("demo")
     .requires("v2.0")
     .single_instance()
     .send_mode("Input")
     .set("hits", 0))

(s.hotkey("ctrl+alt+h")            # 词形式 ctrl+alt+h，也收 AHK 原生 ^!h
   .global_("hits")
   .inc("hits")
   .tooltip(F.format("第 {} 次", V("hits")))
   .sleep(900)
   .tooltip(""))

s.hotstring("btw", "by the way", options="*")
s.hotkey("ctrl+alt+q").exit_app()

print(s.source())        # 看生成的东西
print(s.check())         # 纯语法校验，零副作用
s.save("demo.ahk")       # 落盘
# s.start()              # 常驻运行（热键脚本用这个）
```

生成：

```ahk
#Requires AutoHotkey v2.0
#SingleInstance Force
SendMode("Input")
hits := 0
^!h:: {
    global hits
    hits += 1
    ToolTip(Format("第 {} 次", hits))
    Sleep(900)
    ToolTip()
}
:*:btw::by the way
^!q:: {
    ExitApp(0)
}
```

## 四种用法

| 做什么 | 方法 | 说明 |
| --- | --- | --- |
| 看源码 | `s.source()` / `s.save(path)` | 落盘用 UTF-8 BOM，AHK 认 |
| 语法校验 | `s.check()` | 开头插 `ExitApp(0)`，只解析不执行 |
| 真跑一次 | `s.execute()` | 返回 `RunResult`（stdout/stderr/退出码） |
| 常驻后台 | `s.start()` | 热键/托盘脚本，返回 `Popen` |

需要精细控制就用 `Session`：`Session(s).run(timeout=30)`、`Session(s, exe=...)`。

## 核心概念

**作用域链**：`hotkey` / `if_` / `loop` / `func` / `try_` 都返回一个作用域，
作用域上能继续接语句，`.end()` 回到上一层。

```python
(s.if_(V("a") > 10)
    .set("grade", "大")
  .else_if_(V("a") > 5)
    .set("grade", "中")
  .else_()
    .set("grade", "小")
  .end()                    # 回到 if 的外面
  .msgbox("done"))
```

**表达式**：`Expr` 支持四则、比较、`and_` / `or_`，可以和 Python 原生值混算。

```python
s.set("half", A.ScreenWidth / 2)          # (A_ScreenWidth / 2)
s.if_(F.in_str(A.Clipboard, "error"))     # InStr(A_Clipboard, "error")
s.set("answer", F.ternary(V("n") > 0, 1, 0))
```

**两个命名空间**：`F` 是函数（返回 `Expr`），`A` 是内置变量。
`V("name")` 是裸变量引用。所有 AHK 函数都能通过 `F.xxx()` 调到，
snake_case 自动转 PascalCase（`F.str_len` → `StrLen`），特例有对照表。

**动作动词**：`s.win_activate(...)` / `s.file_append(...)` 这类直接生成一行语句并返回
`self`，继续链。完整清单见 `builtins.ACTION_GROUPS`（9 个组、100+ 个函数）。

**GUI**：控件方法返回 `GuiBuilder`，`g.last` 指向上一个控件，事件回调里拿它读写值。

```python
g = s.gui("工具", "+Resize")
g.text("名字：")
g.edit("", opts="w220")
name_box = g.last                  # g.last 指向上一个加进去的控件
g.button("确定", on_click=lambda h: h.msgbox(F.format("你好，{}", name_box.value)))
g.on_close(lambda h: h.exit_app())
g.show("w320")
```

回调体是 **AHK 语句**（不是 Python），所以脚本脱离 Python 也能跑。
窗口与控件变量会自动 `global` 声明，事件里改得动。

读写控件值：

| 想干的事 | 写法 | 生成 |
| --- | --- | --- |
| 读值 | `ctrl.value` | `__ks_c2.Value` |
| 写值 | `h.set(ctrl.target, "x")` | `__ks_c2.Value := "x"` |
| 直接设 | `ctrl.set("x")`（在链上时） | 同上 |

别写 `h.set(ctrl.var, ...)` —— 那会把控件对象本身覆盖成字符串。

## 功能覆盖

63 项 / 16 个领域，全部由一个脚本验证（`examples/04_showcase.py`）：

| 领域 | 能力 | keyscript 入口 |
| --- | --- | --- |
| 脚本 | 编译期指令 | `requires / single_instance / no_tray_icon / warn / max_threads` |
| 脚本 | 全局设置 | `send_mode / set_key_delay / coord_mode / title_match / persistent` |
| 脚本 | 变量与赋值 | `set / inc / set_expr / unset_` |
| 脚本 | 数组 / Map / 对象 | `set([...]) / map_() / {..}` |
| 脚本 | 常量与内置变量 | `A.Now / A.ScreenWidth / F.raw` |
| 运算 | 字符串 | `F.str_len / sub_str / in_str / str_replace / format / trim` |
| 运算 | 正则 | `F.regex_match / regex_replace` |
| 运算 | 数学 | `F.abs / round / max / min / mod / random / sqrt` |
| 运算 | 类型判断 | `F.is_number / is_integer / is_object / type` |
| 运算 | 三元与逻辑 | `F.ternary / Expr.and_ / or_` |
| 流程 | if / else if / else | `if_ / else_if_ / else_` |
| 流程 | switch / case | `switch_ / case_ / default_` |
| 流程 | 计数循环 | `loop(n) / break_ / continue_` |
| 流程 | 无限循环 | `loop()` |
| 流程 | while | `while_` |
| 流程 | 按行解析文本 | `loop_parse` |
| 流程 | 遍历数组与 Map | `for_each / for_pairs` |
| 流程 | 遍历文件 | `loop_files` |
| 流程 | 裸块与多级跳出 | `block / break_(n)` |
| 函数 | 定义与调用 | `func / return_ / 默认参数` |
| 函数 | 局部与静态变量 | `local_ / static_ / global_` |
| 函数 | 变参 | `func('Sum', 'nums*')` |
| 函数 | 类 / 构造 / 方法 / 属性 | `class_ / ctor / method / prop / field` |
| 函数 | 继承 | `class_(name, base)` |
| 异常 | try / catch / finally | `try_ / catch_ / finally_ / throw_` |
| 热键 | 基本热键 | `hotkey` |
| 热键 | 修饰符与通配 | `hotkey('*#F1')` / `hotkey(spec, options='*')` |
| 热键 | #HotIf 上下文 | `hotif` |
| 热键 | 热字符串（文本） | `hotstring(trigger, replacement, options)` |
| 热键 | 热字符串（代码） | `hotstring(trigger, code=True)` |
| 热键 | 定时器 | `timer(period, once)` |
| 热键 | 暂停 / 重载 | `suspend / pause / reload` |
| 输入 | Send 系列 | `send / type / send_literal` |
| 输入 | 鼠标 | `mouse_move / mouse_click / click` |
| 输入 | 按键等待与状态 | `key_wait / F.get_key_state` |
| 窗口 | 激活与等待 | `win_activate / win_wait / win_wait_active` |
| 窗口 | 移动 / 置顶 / 透明 / 关闭 | `win_move / win_set_always_on_top / win_set_transparent / win_close` |
| 窗口 | 窗口信息 | `F.win_exist / win_get_title / win_get_id` |
| 控件 | 控件文本与点击 | `control_get_text / control_set_text / control_click` |
| 控件 | 窗口消息 | `send_message / post_message` |
| 进程 | 运行程序 | `run / run_wait` |
| 进程 | 进程查询与控制 | `F.process_exist / process_close` |
| 系统 | 环境变量 | `F.env_get / env_set` |
| 系统 | 屏幕与显示器 | `A.ScreenWidth / F.sys_get / F.monitor_get_count` |
| 系统 | 声音 | `sound_beep / sound_set_volume / F.sound_get_volume` |
| 系统 | 时间与日期 | `F.format_time / date_add / date_diff` |
| 系统 | 剪贴板 | `A.Clipboard / copy / clipboard_wait` |
| 文件 | 读写与判断 | `F.file_read / file_append / F.file_exist` |
| 文件 | 路径与目录 | `F.split_path / file_create_dir / dir_delete` |
| 文件 | INI | `F.ini_read / ini_write / ini_delete` |
| 文件 | 注册表 | `F.reg_read / reg_write / reg_delete` |
| 提示 | 消息框与输入框 | `msgbox / input_box / F.msg_box` |
| 提示 | 气泡与工具提示 | `tooltip / tray_tip / splash` |
| GUI | 窗口与控件 | `gui / text / edit / button / show` |
| GUI | 更多控件 | `listview / treeview / progress / slider / tab` |
| GUI | 事件与取值 | `Control.on / Control.value / on_close` |
| 菜单 | 托盘菜单 | `menu / item / sep / attach_tray` |
| 菜单 | 窗口菜单栏 | `gui.menu_bar(menu)` |
| 底层 | COM 对象 | `F.com_object` |
| 底层 | DllCall | `F.dll_call` |
| 底层 | 方法引用 | `F.obj_bind_method` |
| 底层 | 线程与临界区 | `critical / max_threads` |
| 底层 | 退出钩子与错误处理 | `on_exit / on_error` |

跑 `python examples/04_showcase.py` 生成 593 行的 `.ahk`，`--report` 打印上面这张表。

## 踩过的坑（都已在代码里处理）

AHK v2 和 v1 差别很大，下面这些是调试时一个个撞出来的，写在这里省得再撞：

| 坑 | 真相 |
| --- | --- |
| 字符串里的分号 | `"a ; b"` 里的 `;` **仍然**会被当行内注释，把字符串切断。必须写成 `` `; `` |
| 双引号转义 | v2 是 `` `" ``，不是 v1 的 `""` |
| 命令语法 | `FileAppend "x", "*"` 在 v2 直接语法错误，一律要函数调用 |
| 热键键名 | 热键定义写 `^!F1`，Send 写 `{F1}`，两者不能混 |
| 变参 | `Sum(nums*)`，星号在参数名**后面**，不是 `*nums` |
| `catch` 的空类名 | `catch as e` 会触发 AHK 警告；必须 `catch Error as e` |
| `throw` 后的死代码 | `throw` 后面紧跟语句会警告「永远执行不到」，用 `if` 包一层 |
| `SplashTextOn` | v2 已移除，本库用居中 `ToolTip` 等效替代 |
| 标识符大小写 | AHK 标识符不区分大小写，类 `Dog` 和变量 `dog` 会撞；属性 `Name` 和字段 `name` 也会撞 |
| `#Warn` 默认弹框 | 警告默认走 MsgBox，一个警告就能把进程挂死。`check()`/`run()` 会注入 `#Warn All, StdOut` |
| GUI 控件在函数里 | 事件函数里引用控件对象必须 `global`，本库自动生成声明 |
| 运行时错误弹框 | 语法错误走 stderr，**运行时**错误仍会弹模态框 → `run()` 只能用超时兜底 |
| `#SingleInstance` | 按脚本文件名判重，验证脚本必须用唯一文件名，否则实例互相干扰 |

## 目录

```
keyscript/
  emit.py      字面量 / Expr / 语句树渲染
  keys.py      热键名、修饰符、Send 文本转义
  funcs.py     F（函数）与 A（内置变量）命名空间
  builtins.py  动作类 AHK 函数清单（9 组 100+ 条）
  core.py      Stmts 动词集 + Script 结构
  scopes.py    if / loop / switch / try / func / class / hotkey / #HotIf
  gui.py       GuiBuilder / Control / MenuBuilder
  runner.py    Session：落盘、执行、语法校验、常驻
  coverage.py  63 项功能地图 + 全景脚本生成器
examples/
  01_quickstart.py   最小示例（含 --dry）
  02_launcher.py     热键启动器
  03_gui_tool.py     GUI 文本工具
  04_showcase.py     功能全景 / --report 打印能力矩阵
tests/
  test_emit.py   20 项：纯 Python 断言生成的源码文本
  test_live.py   18 项：真跑 AHK，比对 stdout
```

## 测试

```bash
python -m unittest discover -s tests -p "test_*.py"
```

- `test_emit.py` 不碰 AHK，只检查源码文本对不对
- `test_live.py` 真的起 `AutoHotkey64.exe`，把生成脚本的 stdout 读回来比对
  （字符串往返、算术、Format、数组、Map、函数、类、try/catch、循环、剪贴板，
  外加 63 项 demo 的零错误零警告校验）。没装 AHK 的环境自动 skip。
