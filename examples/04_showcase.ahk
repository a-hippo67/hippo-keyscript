; ====================================================================
; AutoHotkey 功能全景  —— 由 keyscript 生成，请勿手改
; ====================================================================
#Requires AutoHotkey v2.0
#SingleInstance Force
#NoTrayIcon
#MaxThreadsPerHotkey 1
#MaxThreadsBuffer false
#UseHook true
; ============================================================
;  脚本 
; ============================================================
; - 编译期指令  [requires / single_instance / no_tray_icon / warn / max_threads]

; - 全局设置  [send_mode / set_key_delay / coord_mode / title_match / persistent]
SendMode("Input")
SetKeyDelay(10, 10, -1)
CoordMode("Mouse", "Screen")
SetTitleMatchMode(2)
Persistent(1)

; - 变量与赋值  [set / inc / set_expr / unset_]
counter := 0
counter += 1
counter += 5
label := "总计"
label .= "："
nothing := ""
nothing := unset

; - 数组 / Map / 对象  [set([...]) / map_() / {..}]
arr := [1, 2, 3, "four"]
empty_arr := []
mapping := Map("a", 1, "b", 2, 3, "three")
record := {name: "张三", age: 20}
first := arr[1]
len := arr.Length

; - 常量与内置变量  [A.Now / A.ScreenWidth / F.raw]
now := A_Now
screen := (A_ScreenWidth "x" A_ScreenHeight)
ver := A_AhkVersion
clip := A_Clipboard
temp := A_Temp

; ============================================================
;  运算 
; ============================================================
; - 字符串  [F.str_len / sub_str / in_str / str_replace / format / trim]
nameLen := StrLen("hello")
head := SubStr("hello world", 1, 5)
pos := InStr("hello world", "world")
fixed := StrReplace("a-b-c", "-", "+")
loud := StrUpper("quiet")
msg := Format("{} 有 {} 个字符", "hi", 2)
clean := Trim("  padded  ")
parts := StrSplit("a,b,c", ",")

; - 正则  [F.regex_match / regex_replace]
if (RegExMatch("a1b2", "\d+")) {
    digits := RegExReplace("a1b2c3", "\D", "")
}

; - 数学  [F.abs / round / max / min / mod / random / sqrt]
a := Abs(-7)
b := Round(3.14159, 2)
c := Max(3, 9, 2)
d := Min(3, 9, 2)
e := Mod(10, 3)
f := Random(1, 100)
g := Sqrt(16)
h := Floor(2.9)
i := Ceil(2.1)

; - 类型判断  [F.is_number / is_integer / is_object / type]
if ((IsNumber("42") && IsInteger(42))) {
    kind := Type("abc")
}
if (IsObject([1, 2])) {
    isobj := true
}

; - 三元与逻辑  [F.ternary / Expr.and_ / or_]
state := ((A_ScreenWidth > 1000) ? "宽屏" : "窄屏")
if (((state && InStr("宽屏", "宽")) || false)) {
    wide := true
}

; ============================================================
;  流程 
; ============================================================
; - if / else if / else  [if_ / else_if_ / else_]
if ((a > 10)) {
    grade := "大"
} else if ((a > 5)) {
    grade := "中"
} else {
    grade := "小"
}

; - switch / case  [switch_ / case_ / default_]
switch grade {
    case "大", "中":
        hint := "够用"
    case "小":
        hint := "偏小"
    default:
        hint := "未知"
}

; - 计数循环  [loop(n) / break_ / continue_]
loop 10 {
    if ((A_Index > 8)) {
        break
    }
    if ((Mod(A_Index, 2) = 0)) {
        continue
    }
    counter += 1
}

; - 无限循环  [loop()]
done := false
loop {
    if (done) {
        break
    }
    Sleep(100)
}

; - while  [while_]
i := 0
while ((i < 5)) {
    i += 1
}

; - 按行解析文本  [loop_parse]
text := "a`nb`nc"
loop Parse, text, "`n" {
    line := A_LoopField
    if ((A_LoopField = "")) {
        continue
    }
}

; - 遍历数组与 Map  [for_each / for_pairs]
for item in arr {
    last := item
}
for k, v in mapping {
    pairs := pairs . k . "=" . v
}

; - 遍历文件  [loop_files]
loop Files, "*.ahk", "F" {
    hit := A_LoopFileName
}

; - 裸块与多级跳出  [block / break_(n)]
{
    scoped := 1
}
loop 3 {
    loop 3 {
        break 2
    }
}

; ============================================================
;  函数 
; ============================================================
; - 定义与调用  [func / return_ / 默认参数]
Greet(name, greeting := "Hello") {
    return Format("{}, {}!", greeting, name)
}
Greet("世界")
greeted := Greet("直接当表达式用")

; - 局部与静态变量  [local_ / static_ / global_]
Tally() {
    static calls := 0
    calls += 1
    global counter
    return calls
}

; - 变参  [func('F', '*args')]
Sum(nums*) {
    total := 0
    for n in nums {
        total += n
    }
    return total
}

; - 类 / 构造 / 方法 / 属性  [class_ / ctor / method / prop / field]
class Animal {
    static Created := 0
    __New(name) {
        this._name := name
        Animal.Created := (Animal.Created + 1)
    }
    Speak() {
        return Format("{} 叫了一声", this._name)
    }
    Name {
        get {
            return this._name
        }
        set {
            this._name := value
        }
    }
}
pet := Animal("旺财")
noise := pet.Speak()

; - 继承  [class_(name, base)]
class Dog extends Animal {
    Fetch() {
        return "叼回来了"
    }
}

; ============================================================
;  异常 
; ============================================================
; - try / catch / finally / throw  [try_ / catch_ / finally_ / throw_]
try {
    if ((a = "")) {
        throw Error("参数为空")
    }
    Run("notepad.exe")
} catch Error as err {
    MsgBox(Format("出错：{}", (err).Message))
} finally {
    attempted := true
}

; ============================================================
;  热键 
; ============================================================
; - 基本热键  [hotkey]
^!s:: {
    Send("Hello")
    Sleep(100)
    Send("^s")
}

; - 热键前缀修饰符  [hotkey('*#F1') / options]
*#F1:: {
    ; 通配 + Win + F1
    ToolTip("按下了")
}
~^c:: {
    ; ~ 不吞掉原键
    copied := A_Clipboard
}

; - #HotIf 上下文  [hotif]
#HotIf WinActive("ahk_exe notepad.exe")
^s:: {
    Send("^s")
    ToolTip("记事本保存")
}
#HotIf
#HotIf WinExist("ahk_class Notepad")
^!n:: {
    MsgBox("记事本在这里")
}
#HotIf

; - 热字符串（文本替换）  [hotstring(replacement=...)]
:*:btw::by the way
::sig::—— Hippo
:*C:omw::on my way

; - 热字符串（代码响应）  [hotstring(code=True)]
Hotstring(":*:dt", __ks_hs_1)

; - 定时器  [timer(period, once)]
SetTimer(__ks_tm_2, 1000, 0)
SetTimer(__ks_tm_3, -800, 0)

; - 热键开关  [suspend / pause / reload]
#F12:: {
    Suspend(true)
    TrayTip("热键已暂停", "", "")
}
#F11:: {
    Reload()
}

; ============================================================
;  输入 
; ============================================================
; - Send 系列  [send / type / send_literal]
Send("^a")
Send("{Delete}")
Send("第一行``n第二行")
SendText("原样输入，{花括号} 也照发")
Send("a{+}b{#}c{^}d{!}e")
SendInput("文字")
SendEvent("文字")
SendPlay("文字")

; - 鼠标  [mouse_move / mouse_click / click]
MouseMove(100, 200, 10)
MouseClick("Left", 100, 200, 1)
Click("Right")
Click("500 400")

; - 按键等待与状态  [key_wait / F.get_key_state]
Send("{Ctrl down}")
KeyWait("ctrl", "")
if (GetKeyState("CapsLock", "T")) {
    ToolTip("大写锁定开着")
}

; ============================================================
;  窗口 
; ============================================================
; - 激活与等待  [win_activate / win_wait / win_wait_active]
WinWait("ahk_exe notepad.exe", "", 3)
WinActivate("ahk_exe notepad.exe")
WinWaitActive("ahk_exe notepad.exe", "", 3)

; - 关闭 / 移动 / 置顶 / 透明  [win_close / win_move / win_set_always_on_top / win_set_transparent]
WinMove(0, 0, 800, 600, "ahk_exe notepad.exe")
WinSetAlwaysOnTop(1, "ahk_exe notepad.exe")
WinSetTransparent(200, "ahk_exe notepad.exe")
WinMinimize("ahk_exe notepad.exe")
WinRestore("ahk_exe notepad.exe")

; - 窗口信息查询  [F.win_exist / win_get_title / win_get_pos]
if (WinExist("ahk_exe notepad.exe")) {
    title := WinGetTitle("ahk_exe notepad.exe")
    hwnd := WinGetID("ahk_exe notepad.exe")
}

; ============================================================
;  控件 
; ============================================================
; - 控件文本与点击  [control_get_text / control_set_text / control_click]
ControlSetText("新内容", "Edit1", "ahk_exe notepad.exe")
old := ControlGetText("Edit1", "ahk_exe notepad.exe")
ControlClick("Button1", "ahk_exe notepad.exe")

; - 窗口消息  [send_message / post_message]
PostMessage(16, 0, 0, "", "ahk_exe notepad.exe")
SendMessage(12, 0, "WM_SETTEXT 的载荷", "Edit1", "ahk_exe notepad.exe")

; ============================================================
;  进程 
; ============================================================
; - 运行程序  [run / run_wait]
Run("notepad.exe")
Run("cmd.exe /c echo hi", "", "Hide")
RunWait("cmd.exe /c pause")

; - 进程查询与控制  [F.process_exist / process_close]
if (ProcessExist("notepad.exe")) {
    ProcessClose("notepad.exe")
}
pid := ProcessExist("explorer.exe")

; ============================================================
;  系统 
; ============================================================
; - 环境变量  [F.env_get / env_set]
tmp := EnvGet("TEMP")
EnvSet("MY_VAR", "hello")
path := EnvGet("PATH")

; - 屏幕与显示器  [A.ScreenWidth / F.sys_get / F.monitor_get_count]
w := A_ScreenWidth
h := A_ScreenHeight
monitors := MonitorGetCount()
dpi := SysGet(90)

; - 声音  [sound_beep / sound_set_volume / F.sound_get_volume]
SoundBeep(800, 200)
SoundSetVolume(50)
vol := SoundGetVolume()
SoundSetMute(false)

; - 时间与日期  [F.format_time / date_add / date_diff]
stamp := FormatTime("yyyy-MM-dd HH:mm:ss")
tomorrow := DateAdd(A_Now, 1, "Days")
days := DateDiff(A_Now, DateAdd(A_Now, 7, "Days"), "Days")

; - 剪贴板  [A.Clipboard / copy / clipboard_wait]
A_Clipboard := "写进剪贴板"
ClipWait(1)
got := A_Clipboard
A_Clipboard := ""

; ============================================================
;  文件 
; ============================================================
; - 读写与判断  [F.file_read / file_append / F.file_exist]
exists := FileExist("C:\Windows\win.ini")
if (exists) {
    content := FileRead("C:\Windows\win.ini")
    FileAppend("追加一行``n", "C:\Temp\ks_demo.log")
}

; - 路径拆分与目录  [F.split_path / file_create_dir / dir_delete]
DirCreate("C:\Temp\ks_demo")
SplitPath("C:\Temp\ks_demo\a.txt", "&name", "&dir", "&ext")
DirDelete("C:\Temp\ks_demo")

; - INI  [F.ini_read / ini_write / ini_delete]
IniWrite("hello", "C:\Temp\ks.ini", "Demo", "Key")
v := IniRead("C:\Temp\ks.ini", "Demo", "Key", "默认值")

; - 注册表  [F.reg_read / reg_write / reg_delete]
home := RegRead("HKCU\Environment", "Path")
RegWrite("demo", "HKCU\Software\keyscript", "Flag")

; ============================================================
;  提示 
; ============================================================
; - 消息框与输入框  [msgbox / input_box / F.msg_box]
MsgBox("你好", "OK Iconi", "提示")
InputBox("请输入名字", "输入", "", "张三")
answer := InputBox("再来一次", "输入")

; - 气泡与工具提示  [tooltip / tray_tip / splash]
ToolTip("鼠标位置提示", 100, 100, 2)
Sleep(500)
ToolTip("")
TrayTip("托盘气泡", "标题", "")
ToolTip("启动画面", A_ScreenWidth // 2, A_ScreenHeight // 3, 1)
Sleep(300)
ToolTip()

; ============================================================
;  GUI 
; ============================================================
; - 窗口与控件  [gui / text / edit / button / show]
__ks_gui_4 := Gui("+Resize", "keyscript 演示")
__ks_gui_4.SetFont("s10", "Microsoft YaHei")
__ks_c1 := __ks_gui_4.Add("Text", "", "名字：")
__ks_c2 := __ks_gui_4.Add("Edit", "w220", "")
__ks_c3 := __ks_gui_4.Add("CheckBox", "checked", "记住我")
__ks_c4 := __ks_gui_4.Add("DropDownList", "Choose1", "选项 A|选项 B")
__ks_c5 := __ks_gui_4.Add("Button", "Default", "确定")
__ks_c5.OnEvent("Click", __ks_ev_5)
__ks_c6 := __ks_gui_4.Add("Button", "", "取消")
__ks_c6.OnEvent("Click", __ks_ev_6)
__ks_gui_4.OnEvent("Close", __ks_ev_7)
__ks_gui_4.Show("w320 h240")

; - 更多控件  [listview / treeview / progress / slider / tab]
__ks_gui_8 := Gui("", "控件大全")
__ks_c1 := __ks_gui_8.Add("GroupBox", "", "分组")
__ks_c2 := __ks_gui_8.Add("Radio", "Checked", "单选一")
__ks_c3 := __ks_gui_8.Add("Radio", "", "单选二")
__ks_c4 := __ks_gui_8.Add("Progress", "w200 Range0-100")
__ks_c5 := __ks_gui_8.Add("Slider", "w200 Range0-100 AltSubmit")
__ks_c6 := __ks_gui_8.Add("ListBox", "", "甲|乙|丙")
__ks_c7 := __ks_gui_8.Add("ListView", "w300 h100")
__ks_c8 := __ks_gui_8.Add("Tab3", "", "页一|页二")
__ks_c9 := __ks_gui_8.Add("Link", "", "<a href=`"https://www.autohotkey.com`">官网</a>")
__ks_c10 := __ks_gui_8.Add("UpDown", "Range1-10")
__ks_c11 := __ks_gui_8.Add("DateTime", "")
__ks_gui_8.Show("w340")

; - 控件事件与取值  [Control.on / Control.value / on_close]
__ks_gui_9 := Gui("", "事件")
__ks_c1 := __ks_gui_9.Add("Edit", "w200", "初始")
__ks_c2 := __ks_gui_9.Add("Text", "w200", "")
__ks_c3 := __ks_gui_9.Add("Button", "", "提交")
__ks_c3.OnEvent("Click", __ks_ev_10)
__ks_gui_9.Hide()
__ks_gui_9.OnEvent("Escape", __ks_ev_11)
__ks_gui_9.Show("")

; ============================================================
;  菜单 
; ============================================================
; - 托盘菜单  [menu / item / sep / attach_tray]
trayMenu := Menu()
trayMenu.Add("打开记事本", __ks_ev_12)
trayMenu.Add()
trayMenu.Add("退出", __ks_ev_13)

; - 窗口菜单栏  [menu / attach via gui.menu_bar]
barMenu := Menu()
barMenu.Add("文件")
barMenu.Add("新建", __ks_ev_14)
barMenu.Add("打开", __ks_ev_15)
__ks_gui_16 := Gui("", "带菜单")
__ks_c1 := __ks_gui_16.Add("Text", "", "窗口菜单栏在标题下")
__ks_gui_16.MenuBar := barMenu
__ks_gui_16.Show("w300")

; ============================================================
;  底层 
; ============================================================
; - COM 对象  [F.com_object / eval_stmt]
shell := ComObject("Shell.Application")
wmi := ComObject("WScript.Shell")
; COM 方法调用：
result := wmi.Exec("cmd /c echo hi").StdOut.ReadAll()

; - DllCall  [F.dll_call]
ticks := DllCall("GetTickCount")
cursor := DllCall("GetCursorPos", "Ptr", buf := Buffer(8, 0))

; - 对象枚举与方法引用  [ObjBindMethod / for_pairs]
for k, v in record {
    ; 遍历对象属性
}
bound := ObjBindMethod(pet, "Speak")

; - 线程与临界区  [critical / thread / max_threads]
Critical("On")
; 临界区内不会被其他线程打断
Critical("Off")

; - 退出钩子与错误处理  [on_exit / on_error]
__ks_exit_17(ExitReason, ExitCode) {
    ; 退出前保存状态
    saved := true
}
OnExit(__ks_exit_17)
__ks_err_18(err, mode) {
    ; 未捕获异常
    lastError := err.Message
}
OnError(__ks_err_18)


; --------------------------------------------------------------------
; 回调与辅助函数
; --------------------------------------------------------------------

__ks_hs_1(*) {
    SendInput(FormatTime("yyyy-MM-dd HH:mm"))
    return
}

__ks_tm_2(*) {
    ToolTip(Format("第 {} 秒", A_TickCount // 1000))
}

__ks_tm_3(*) {
    boot := true
}

__ks_ev_5(*) {
    global __ks_gui_4, __ks_c1, __ks_c2, __ks_c3, __ks_c4, __ks_c5
    MsgBox(Format("你好，{}", __ks_c2.Value))
}

__ks_ev_6(*) {
    global __ks_gui_4, __ks_c1, __ks_c2, __ks_c3, __ks_c4, __ks_c5, __ks_c6
    ExitApp(0)
}

__ks_ev_7(*) {
    global __ks_gui_4, __ks_c1, __ks_c2, __ks_c3, __ks_c4, __ks_c5, __ks_c6
    ExitApp(0)
}

__ks_ev_10(*) {
    global __ks_gui_9, __ks_c1, __ks_c2, __ks_c3
    __ks_c2.Value := __ks_c1.Value
}

__ks_ev_11(*) {
    global __ks_gui_9, __ks_c1, __ks_c2, __ks_c3
}

__ks_ev_12(*) {
    Run("notepad.exe")
}

__ks_ev_13(*) {
    ExitApp(0)
}

__ks_ev_14(*) {
    MsgBox("新建")
}

__ks_ev_15(*) {
    MsgBox("打开")
}
