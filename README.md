<div align="center">

# 桌面摸鱼 DeskPond

**上班摸鱼，真的在摸鱼。**

把鹈鹕镇的一角搬到桌面底边：专注 25 分钟种地长大，休息 5 分钟垂钓攒图鉴、投出货箱结账。  
macOS 与 Windows 双端原生体验，全部界面、图标与中文字体直接取自你本机的《星露谷物语》。

[![Release](https://img.shields.io/github/v/release/SimoneScoop/DeskPond?color=c97a2b&label=release)](https://github.com/SimoneScoop/DeskPond/releases/latest)
[![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Windows-8a5a2b)](#下载)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776ab)](#需要什么)
[![License](https://img.shields.io/badge/license-MIT-2e7d32)](LICENSE)

中文 · [English](README.en.md) · [更新记录 v2.0.0](CHANGELOG.md)

<img src="docs/media/fishing.gif" alt="专注结束后屏幕底部升起鱼塘：抛竿、看到「！」、按住鼠标溜鱼、钓上来" width="700">

</div>

> **像游戏 Mod 一样运行**：所有美术贴图、原版字体、鱼类与作物数据都在运行时从**你电脑上安装的正版《星露谷物语》**读取并缓存在本地。本仓库只含原创代码，不含任何游戏素材。

---

## v2.0 有什么不一样

如果你喜欢星露谷那种“克制、温暖、点一下就有回应”的手感，v2.0 把几乎每一块像素都重新打磨了一遍：

- **星露谷原版木框 HUD 与天气天窗**（macOS）：点菜单栏不再弹出灰白系统列表，而是展开星露谷木框仪表盘——顶部暖羊皮纸天窗贴着原版四季与天气徽章，还会悄悄飘过春樱、夏蝶、秋枫、细雨与雪花；全应用彻底告别系统 Emoji
- **经典「出货箱」与每日收益结算小票**：渔获、收成与宝箱矿石默认先攒进小镇商店的原版木头出货箱，攒满一批点「全部出货」，原地展开星露谷风**「今日出货结算」小票**按三类结账入袋（也支持一键切回自动卖出）
- **亲手收获的桌面小农田**：完成一个番茄 = 农田过一天；开始专注时泥土变深并冒起 0.8s 自动洒水微水花；作物成熟亮起原版金星、**绝不枯萎**，在桌面直接单击就能亲手收获（也可在偏好里切回自动收获）
- **水面随钓点与天气变脸**：河流清蓝、山顶湖深青、海边蔚蓝、秘密森林翠绿、沙漠晴青；雨天点点涟漪、四季飘花飘雪；完美起竿时竖条顶亮起金色 `PERFECT!`
- **自选春夏秋冬**：支持「跟随现实」或手动切换春 / 夏 / 秋 / 冬，冬天也能去皮埃尔那里买种子、补齐反季鱼图鉴
- **克制、跟手的微动效**：全应用统一轻快动效并自动尊重系统的「减少动态效果」；水面支持通栏 / 半屏 / 角落与半透明调节，老板键一秒隐身

---

## 下载

先确认电脑上已安装正版《星露谷物语》（Steam / GOG / App Store / Xbox App 均可），再按系统下载。

### 普通用户：直接下载打包版（推荐）

前往 **[Releases 最新版本](https://github.com/SimoneScoop/DeskPond/releases/latest)** 的 `Assets` 下载，无需安装 Python：

| 系统 | 下载文件 | 使用方式 |
| --- | --- | --- |
| **Windows** 10 / 11 | `DeskPond-Windows.zip` | 解压 → 进入 `DeskPond` 文件夹 → 双击 `DeskPond.exe` |
| **macOS**（Apple Silicon M1 及以上） | `DeskPond-macOS.zip` | 解压 → 把 `DeskPond.app` 拖进「应用程序」→ 双击打开 |

**首次打开会被系统拦一次**（程序使用自签名而未购买付费开发者证书，属正常现象）：

- **Windows**：弹出「Windows 已保护你的电脑」→ 点「更多信息」→「仍要运行」
  - 首次启动会弹出「正在从《星露谷物语》读取素材」，大约需要 30 秒到 2 分钟（之后秒开）
  - 启动后图标在右下角系统托盘里，**Windows 常会把新图标收进任务栏右侧的 `^` 箭头内**，点开即可拖到任务栏常驻
  - 若启动异常会弹窗提示，日志位于 `%APPDATA%\DeskPond\deskpond.log`，欢迎附日志提 [Issue](https://github.com/SimoneScoop/DeskPond/issues)
- **macOS**（只需操作一次）：
  1. 用系统自带工具解压 zip，把 `DeskPond.app` 拖进「应用程序」并双击打开
  2. 看到「无法打开“DeskPond”，因为 Apple 无法检查其是否包含恶意软件」→ 点「好」
  3. 打开「系统设置 → 隐私与安全性」，拉到底部「安全性」，在「已阻止“DeskPond”」旁点「仍要打开」
  4. 输入开机密码，在确认框里再点一次「仍要打开」

  如果第 3 步未看到「仍要打开」或提示「已损坏」，在「终端」运行一次即可恢复：
  ```bash
  xattr -cr /Applications/DeskPond.app
  ```

启动成功后，macOS 顶部菜单栏会出现原版像素小图标（不占 Dock），Windows 右下角托盘会出现原版红白浮漂图标。  
macOS 若需使用全局老板键 `⌥⌘F`，请到「系统设置 → 隐私与安全性 → 辅助功能」勾选 `DeskPond`。

> Intel 芯片的 Mac 暂无预打包版，请使用下方的 [源码运行](#安装与运行macos) 方式。

### 进阶：从源码运行

不会用 git 可直接下载 **[最新源码 zip](https://github.com/SimoneScoop/DeskPond/archive/refs/heads/main.zip)** 解压，或 `git clone` 后按对应系统步骤运行。

---

## 目录

- [v2.0 有什么不一样](#v20-有什么不一样)
- [下载](#下载)
- [看看效果](#看看效果)
- [安装与运行：macOS](#安装与运行macos)
- [安装与运行：Windows](#安装与运行windows)
- [怎么玩](#怎么玩)
- [快捷键](#快捷键)
- [菜单栏与托盘](#菜单栏与托盘)
- [玩法细节](#玩法细节)
- [常见问题](#常见问题)
- [数据放在哪](#数据放在哪)
- [开发](#开发)
- [声明](#声明)

---

## 看看效果

<table>
<tr>
<td align="center" width="50%"><img src="docs/media/farm.gif" alt="桌面农田：番茄钟推动作物生长，成熟亮金星可直接点击收获" width="300"><br><sub><b>桌面农田</b>：专注自动洒水，成熟亮金星，单击直接亲手收获</sub></td>
<td align="center" width="50%"><img src="docs/media/album.gif" alt="收藏图鉴：原版收藏菜单风格，鱼、杂物与宝物、作物、浮漂四个标签" width="380"><br><sub><b>收藏图鉴</b>：原版「收藏」菜单样式，像素绿星标提示此刻可钓</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/media/shop.gif" alt="小镇商店：钓具、皮埃尔种子与出货箱三合一，支持选种与扩建" width="380"><br><sub><b>小镇商店与农田</b>：威利钓具、皮埃尔种子、经典出货箱与每日结算</sub></td>
<td align="center"><img src="docs/media/dialog.gif" alt="原版风格的自定义时长对话框，支持箭头加减或直接键入数字" width="300"><br><sub><b>原版像素对话框</b>：支持箭头加减或直接键入数字（带闪烁像素光标）</sub></td>
</tr>
</table>

<sub>演示动图使用离屏录制脚本（`tools/make_media.py`）录制，画面中的游戏美术版权归 ConcernedApe 所有。</sub>

---

## 需要什么

| 项目 | macOS | Windows |
| --- | --- | --- |
| 操作系统 | macOS（Apple Silicon 开发实测） | Windows 10 / 11 |
| Python（仅源码运行需要） | 3.9 及以上 | 3.9 及以上（安装时勾选 *Add python.exe to PATH*） |
| 依赖库 | PyObjC（`requirements.txt`） | PySide6（`requirements-windows.txt`） |
| 正版游戏 | 《星露谷物语》1.5 或 1.6（Steam / GOG / App Store） | 《星露谷物语》1.5 或 1.6（Steam / GOG / Xbox App） |

> macOS 与 Windows 共用 100% 游戏逻辑与界面数据模型，分别采用原生 AppKit（PyObjC）和 Qt（PySide6）绘制，并且每次发布都会在 GitHub 的 Windows 与 macOS 真机环境跑通全套单元测试、UI 冒烟测试与打包体自检。

---

## 安装与运行：macOS

> 不想配置环境可直接用上方 [下载](#下载) 的 `DeskPond-macOS.zip`。

1. 安装 Python 3.9+（[python.org](https://www.python.org/downloads/macos/)）
2. 下载并解压源码，或 `git clone https://github.com/SimoneScoop/DeskPond.git`
3. 打开「终端」，进入项目目录后运行：

```bash
python3 -m pip install -r requirements.txt
python3 run.py
```

首次启动会自动查找游戏目录并解码缓存素材（含中文字体，约十几秒，之后秒开）。如未自动找到，会弹窗让你手动选择游戏目录（Steam 常见路径：`~/Library/Application Support/Steam/steamapps/common/Stardew Valley`，也支持 [StardewXnbHack](https://github.com/Pathoschild/StardewXnbHack) 解包目录或环境变量 `DESKPOND_GAME_DIR`）。

---

## 安装与运行：Windows

> 不想配置环境可直接用上方 [下载](#下载) 的 `DeskPond-Windows.zip`。

1. 安装 Python 3.9+（[python.org](https://www.python.org/downloads/windows/)），**务必勾选 `Add python.exe to PATH`**
2. 下载并解压源码，进入文件夹后在地址栏输入 `cmd` 回车，执行：

```bat
python -m pip install -r requirements-windows.txt
python run_win.pyw
```

之后直接**双击 `run_win.pyw`** 即可无黑窗启动。支持自动扫描 Steam（含多盘 Steam 库）、GOG 与 Xbox App 安装路径；也可双击 `tools\build_windows.bat` 在本机自行打包 `dist\DeskPond\DeskPond.exe`。

| 特性 | macOS | Windows |
| --- | --- | --- |
| 主入口 | 菜单栏像素图标 → 原版星露谷木框 HUD | 右下角托盘图标 → 星露谷木框托盘菜单 |
| 鱼塘位置 | 贴合 Dock 上沿 | 贴合任务栏上沿 |
| 老板键 | `⌥⌘F`（需辅助功能授权） | `Ctrl+Alt+F`（免授权） |

---

## 怎么玩

1. 点击菜单栏 / 托盘图标 → **开始专注**（桌面农田自动播种、泥土变深并冒起 0.8s 洒水微水花）
2. 专注结束，屏幕底部升起当前钓点与天气对应的鱼塘水面
3. **点击水面**抛竿：**点得越靠下水越深**，偏爱深水的鱼更容易上钩且体型更大
4. 浮漂冒出原版 **「！」** 时点击拉钩（早点吓跑，晚点溜走）
5. 竖条出现后**按住鼠标**抬升绿条、松开下落，让绿条罩住小鱼直至右侧进度满格；全程不脱框达成 **完美钓起（`PERFECT!`）**，品质直升一档
6. 摸鱼时间到，当前正在溜的鱼会让你安心钓完，随后水面悄然退下，衔接下一轮专注

专注与摸鱼彼此独立：空闲时点 **「抛竿摸鱼 / 摸鱼一会儿」** 即可不开番茄钟直接摸一塘。时长支持 `25+5`、`45+10`、`50+10` 或自定义（专注 1–180 分钟、摸鱼 1–60 分钟）。

---

## 快捷键

| 操作 | macOS | Windows |
| --- | --- | --- |
| 老板键：水面一秒隐藏 / 恢复 | `⌥⌘F` | `Ctrl+Alt+F` |
| 在鼠标位置呼出主控面板 / 菜单 | `⌥⌘M` | `Ctrl+Alt+M` |
| 鼠标在水面上时快速藏起来 | `Esc` | `Esc` |
| 关闭图鉴、商店、农田等窗口 | `Esc` / `⌘W` / 红叉 | `Esc` / `Ctrl+W` / 红叉 |
| 水面 / 桌面农田快捷菜单 | 右键（星露谷木框菜单） | 右键（星露谷木框菜单） |
| 拖动调整水面高度 | 拖水面顶边，双击恢复 | 拖水面顶边，双击恢复 |
| 桌面农田快捷操作 | 单击成熟作物收获 / 双击打开农田 | 单击成熟作物收获 / 双击打开农田 |
| 自定义时长对话框 | `◀ ▶`（`Shift` 每次 ±5）或直接键入数字，`Tab` 切换，回车确认 | 同左 |

---

## 菜单栏与托盘

| 状态 | macOS 菜单栏 | Windows 托盘 |
| --- | --- | --- |
| 空闲 | 原版像素图标（随图鉴进度解锁变化；可在 HUD 偏好设置切「彩色原版 / 极简单色」） | 原版红白浮漂 → 收集 10 种变太阳鱼 → 24 种变河豚 |
| 专注中 | 原版像素番茄 + 等宽倒计时（如 `24:59`） | 红圈 + 剩余分钟 |
| 摸鱼中 | 原版像素小鱼 + 等宽倒计时（如 `04:59`） | 蓝圈 + 剩余分钟 |
| 暂停 | 原版像素图标 + 倒计时（暂停态） | 灰圈 |

---

## 玩法细节

<details>
<summary><b>会上钩的鱼（原版规则 + 自选四季）</b></summary>

完整复刻《星露谷物语》的**钓点、季节、时段、天气与水深**规则：

- **六大钓点**：镇上河流、山顶湖、海边、煤矿森林河；图鉴收集 10 种解锁**秘密森林**，20 种解锁**沙漠**
- **季节与时段**：默认跟随现实月份与钟点（凌晨加班也能遇到夜行鱼）；也可随时手动切到春 / 夏 / 秋 / 冬，冬天照样买种子、补图鉴
- **每日天气**：不联网、本地按日期生成稳定天气；雨天鱼只在下雨天出没，水面与顶部天窗同步呈现对应天气氛围
- **原版概率与难度**：按原版生成倍率、水深与钓鱼等级抽鱼，没抽中则捞起海草、绿藻或杂物；「轻松」难度在捞到杂物时会自动重抽一次。传说之鱼不出现
</details>

<details>
<summary><b>成长：钓鱼等级、品质、宝箱、39 种浮漂</b></summary>

- **钓鱼等级（0–10）**：经验公式与升级门槛照原版，等级越高绿条越长
- **品质与完美一竿**：按尺寸分普通 / 银星 / 金星；全程不脱框达成完美钓起（竖条顶亮 `PERFECT!`），品质再升一档（金星 + 完美 = **铱星**）
- **钓鱼宝箱**：溜鱼时约 15% 出现，用绿条罩住蓄满并把鱼钓上来即可收入囊中，开出鱼饵、当季种子或 14 种原版矿石宝石
- **39 种浮漂**：还原 1.6 威利浮漂机，每多收集 2 种新鱼解锁一种，支持固定款式或「随机（每次抛竿换一个）」
</details>

<details>
<summary><b>小镇商店：威利钓具 + 皮埃尔种子 + 经典出货箱</b></summary>

原钓具店已升级为左侧三标签的**小镇商店**（悬停左侧图标弹出名称小木牌）：

1. **威利钓具店**：按原版路线升级装备（配件无耐久损耗，轻量省心）：

| 物品 | 价格 | 条件 | 效果 |
| --- | --- | --- | --- |
| 玻璃纤维钓竿 | 1,800g | 钓鱼 2 级 | 可挂鱼饵 |
| 铱金钓竿 | 7,500g | 钓鱼 6 级 | 可挂鱼饵 + 1 个浮漂配件 |
| 鱼饵 | 50g / 10 个 | 玻璃纤维以上 | 咬钩等待时间减半 |
| 旋转亮片 / 陷阱浮标 | 500g | 铱金钓竿 | 咬钩更快 / 脱框时进度掉得更慢 |
| 软木浮标 / 寻宝者 | 750g | 铱金钓竿 | 绿条加长 / 宝箱进度不回退 |

2. **皮埃尔种子店**：按当前季节（含自选季节）以原版价格出售种子，并在钓鱼 3 级后提供 **2,500g 农田扩建（3 块 → 6 块）**：

| 季节 | 出售种子 |
| --- | --- |
| 春 | 防风草 20g、土豆 50g、甘蓝 70g、花椰菜 80g |
| 夏 | 小麦 10g、辣椒 40g、番茄 50g、甜瓜 80g |
| 秋 | 茄子 20g、小白菜 50g、南瓜 100g、玉米 150g |

3. **出货箱（默认开启）**：钓到的鱼、收获的作物与宝箱开出的矿石宝石自动存进出货箱，按原版品质倍率计价（银星 ×1.25、金星 ×1.5、铱星 ×2）。支持单类卖出或点击「全部出货」——原地展开星露谷风**「今日出货结算」小票**，分垂钓、农田、矿石三行汇总入账。如更喜欢随钓随卖，可在偏好设置里随时切回「自动卖出」。
</details>

<details>
<summary><b>农田：专注自动洒水 + 亲手收获</b></summary>

农田跟着番茄钟走，不打扰工作也不怕忘记：

- **开始专注即播种洒水**：空地自动补种手头种子（当季优先），首次和每天首个番茄还会送当季种子；开始专注瞬间泥土变深并冒起 0.8s 像素小水花
- **完成一个番茄 = 农田过一天**：不惩罚、不枯萎，跨季也照常成熟
- **亲手收获（默认开启）**：成熟作物留在田里亮起原版金星——在**桌面农田单击成熟作物**直接收获冒图标，或在**「我的农田」**点单块地 / 右上「★ 全部收获」一键收取（换取鱼饵、进图鉴并入出货箱）。习惯全自动也可在设置里一键切换「自动收获」
- **精细规划**：在「我的农田」点未成熟或空地可指定下次种什么，悬停种子图标即可在底部看到季节、成熟番茄数与售价；双击桌面农田即可直达
</details>

<details>
<summary><b>收藏图鉴</b></summary>

还原原版「收藏」菜单，左侧四个图标标签（鱼 / 杂物与宝物 / 作物 / 浮漂）带悬停名称小木牌。支持筛选「现在能钓 / 全部 / 本季 / 当前钓点」，鱼格右上亮起**像素菱形绿星标**标明此刻可钓；收集满 10 种、24 种与全图鉴解锁原版金星称号。
</details>

<details>
<summary><b>运行时读取了游戏里的哪些文件</b></summary>

| 游戏文件 | 用途 |
| --- | --- |
| `LooseSprites/Cursors` | 钓鱼竖条、绿条、小鱼、水面、宝箱、原版时钟四季/天气徽章、说明框、标签、品质星、箭头、红叉 |
| `Maps/springobjects` | 鱼、杂物、宝物、矿石宝石、种子与番茄图标 |
| `Buildings/Shipping Bin` | 小镇商店「出货箱」的原版木头出货箱图标 |
| `TileSheets/emotes` | 咬钩时的「！」气泡 |
| `TileSheets/bobbers` | 39 种浮漂（1.6；1.5 自动退回代码绘制） |
| `TileSheets/crops` + `Data/Crops` | 作物多阶段生长贴图与天数 |
| `TerrainFeatures/hoeDirt`、`LooseSprites/Fence1` | 桌面农田干/湿锄地与木栅栏 |
| `TileSheets/tools` | 钓具店的鱼竿图标 |
| `Data/Fish` | 鱼类难度、游动 AI、尺寸、季节、时段、天气、水深与上钩倍率 |
| `Strings/Objects` + `.zh-CN` | 中文名与原版描述（1.5 自动兼容 `Data/ObjectInformation`） |
| `Fonts/SmallFont.zh-CN`、`Fonts/SpriteFont1.zh-CN` | 游戏原版中文字体（缺失时自动退回系统字体） |

原生 `.xnb`（含 LZX 压缩、DXT 贴图与 SpriteFont）由纯 Python 解码，不依赖任何外部解包器。
</details>

---

## 常见问题

**菜单栏图标被刘海或长菜单挡住了？**  
按 `⌥⌘M` 可直接在鼠标位置呼出星露谷木框 HUD；也可按住 `⌘` 将菜单栏图标往右侧拖动固定。

**想改回「钓上来自动卖掉」或「作物成熟自动收获」？**  
在 macOS 的 HUD「偏好设置 → 常用设置」或 Windows 的「托盘菜单 → 设置」中，都可以一键切换「出货箱 / 自动卖出」与「手动收获 / 自动收获」。

**老板键没反应？**  
macOS 需要在「系统设置 → 隐私与安全性 → 辅助功能」授权 DeskPond（源码运行则授权终端 / Python）；Windows 若被其他软件占用快捷键，菜单内会有提示。鼠标在水面上时按 `Esc` 也能立刻藏起水面。

**更新游戏或升级 DeskPond 后素材没刷新？**  
新版本缓存版本号升级时会自动重建缓存；也可在设置里点击「重新读取游戏素材」手动刷新。

**会改动我的《星露谷物语》存档吗？**  
绝不会。程序仅以只读方式读取游戏素材，DeskPond 自己的图鉴、金币、出货箱和农田全部保存在独立数据目录里。老版本「摸鱼钓鱼 / MoyuFishing」用户首次启动新版会自动无损迁移存档。

---

## 数据放在哪

| 内容 | macOS | Windows |
| --- | --- | --- |
| 图鉴、金币、出货箱、农田存档 | `~/Library/Application Support/DeskPond/collection.json` | `%APPDATA%\DeskPond\collection.json` |
| 偏好设置 | 同目录 `prefs.json` | 同目录 `prefs.json` |
| 游戏素材本地缓存 | 同目录 `game_cache/` | 同目录 `game_cache\` |

删除 `game_cache` 下次启动自动重建；删除 `collection.json` 即重新开档。老版本存档升级 v2.0 自动补齐字段，不会丢失数据。

---

## 开发

```bash
./selfcheck.sh                                        # 运行核心逻辑、PyObjC 与界面冒烟测试
python3 tests/test_qt_smoke.py --shots snapshots/win  # 离屏运行 Windows Qt 冒烟测试并截图（需 PySide6）
python3 tools/copy_ref.py                             # 复制原版贴图和字体到 _game_ref/ 供本地调试
python3 tools/make_media.py                           # 录制 README 演示动图（需 PySide6、Pillow）
python3 tools/export_clean.py                         # 导出只含代码与文档的干净副本（防误传游戏素材）
```

**自动化发布**：在 GitHub 发布新 Release 时，`.github/workflows/build.yml` 会在 `windows-latest` 与 `macos-latest` 上先跑通双端单元测试与 UI 冒烟测试，再分别打包并执行 Windows 真机 `DeskPond.exe --selftest` 自检与 macOS ad-hoc 重签验证，最后自动挂载 `DeskPond-Windows.zip` 和 `DeskPond-macOS.zip`。

> `_game_ref/`、`snapshots/` 与 `game_cache/` 包含游戏素材，严禁提交到仓库。

**目录速览**：核心玩法逻辑完全跨平台复用；`src/ui/` 为 macOS（PyObjC）界面，`src/win/` 为 Windows（PySide6 / Qt）界面。

```text
src/
  minigame.py        钓鱼小游戏物理（绿条、鱼的游动、宝箱与完美判定）
  session.py         单次摸鱼状态机（升起 → 抛竿 → 咬钩 → 溜鱼 → 结果 → 退下）
  pomodoro.py        番茄钟计时
  fishdata.py        解析 Data/Fish、原版上钩概率、季节覆盖与杂物
  world.py           六大钓点、每日天气、水深映射
  progression.py     钓鱼等级、品质、经验、宝箱与 39 种浮漂解锁
  farm.py            农田成长、手动/自动收获、种子商店与 6 格扩建
  gear.py            钓具、鱼饵、浮漂配件、鱼/作物/矿石原版售价
  collection.py      存档与星露谷出货箱持久化
  paths.py           跨平台数据目录（含旧名自动迁移）
  gamecontent/       游戏查找与纯 Python XNB / LZX / DXT / SpriteFont 解码缓存
  ui/
    *_model.py       双端共用的界面数据与排版模型（菜单、图鉴、农田、商店、对话框）
    motion.py        统一动效曲线与系统「减少动态效果」适配
    hud_popover.py   macOS 原版星露谷木框 HUD 与顶部天气天窗
    context_menu.py  macOS 原版星露谷木框右键菜单
    bitfont.py       原版位图字体排版（双端共用）
    *.py             macOS 窗口与视图
  win/               Windows（PySide6）全部窗口、托盘、水面与 Win32 接口
  app.py             macOS 入口与主循环
run.py / run_win.pyw 启动入口
docs/media/          README 演示动图
```

欢迎提交 Issue 和 PR，提 PR 前请先跑通 `./selfcheck.sh`。完整变更记录见 [CHANGELOG.md](CHANGELOG.md)。

---

## 声明

非官方粉丝作品，与 ConcernedApe 无关，也未获其认可。Stardew Valley 及其美术、字体和数据版权归 ConcernedApe LLC 所有。

本仓库只包含原创代码，不含任何游戏素材文件：程序运行时从用户自己安装的正版游戏中读取素材，并仅缓存在本机。README 中的动图为程序运行画面录屏，仅用于功能展示。第三方代码来源与许可见 [NOTICE.md](NOTICE.md)。

代码以 [MIT](LICENSE) 许可发布。
