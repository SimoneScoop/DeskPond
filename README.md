<div align="center">

# 桌面摸鱼 DeskPond

**上班摸鱼，真的在摸鱼。**

写完一轮，田里就过了一天。休息时间一到，电脑屏幕底边升起一小片鱼塘。

[下载最新版](https://github.com/SimoneScoop/DeskPond/releases/latest) · [English](README.en.md) · [更新记录](CHANGELOG.md) · [反馈问题](https://github.com/SimoneScoop/DeskPond/issues)

<img src="docs/media/fishing.gif" width="700" alt="桌面底部的鱼塘。点击抛竿，浮漂冒出感叹号，再用鼠标控制绿条跟住鱼">

</div>

DeskPond 是一款独立的桌面番茄钟。默认专注 25 分钟，短休息 5 分钟。你可以在专注时种菜，在休息时钓鱼，也可以直接抛竿玩一会儿。

> **电脑上需要先装好正版《星露谷物语》。** DeskPond 从本机读取游戏贴图、字体和数据，不需要同时启动游戏或安装 SMAPI。它有独立的农田、图鉴和金币，不会把进度写回游戏。非官方粉丝作品，当前界面以简体中文为主。

## 下载与启动

打开 [Releases 最新版](https://github.com/SimoneScoop/DeskPond/releases/latest)，展开 **Assets**，下载对应系统的 ZIP。打包版自带运行环境。标有 Source code 的文件供开发者使用。

| 电脑 | 文件 | 首次启动 |
| --- | --- | --- |
| Windows 10 / 11，x64 | [DeskPond-Windows.zip](https://github.com/SimoneScoop/DeskPond/releases/latest/download/DeskPond-Windows.zip) | 完整解压，进入 DeskPond 文件夹，双击 DeskPond.exe。保留旁边的 _internal 文件夹。到右下角托盘找浮漂图标，必要时展开隐藏图标。 |
| Mac，Apple 芯片（M 系列） | [DeskPond-macOS.zip](https://github.com/SimoneScoop/DeskPond/releases/latest/download/DeskPond-macOS.zip) | 解压，进入 DeskPond 文件夹，把 DeskPond.app 拖到「应用程序」后打开。图标在屏幕顶部菜单栏，Dock 中没有图标。 |

- **第一次启动**需要读取本机游戏并建立缓存，请稍候。未自动找到时，选择游戏安装目录或其中的 Content 文件夹。仅有手机、主机上的游戏无法提供电脑所需的文件。
- **升级**时先退出旧版。Windows 将新版解压到新文件夹，Mac 替换应用。保留独立数据目录，重要存档建议先备份。
- **系统安全提示**可能因设备设置而异。Mac 包使用临时签名，未做 Apple 公证；Windows 包没有发布者证书。请先核对仓库、版本和发布页的 SHA-256。若提示已损坏、含恶意软件，或无法确认来源，请停止运行并反馈。参阅 [Apple 的 Mac 安全说明](https://support.apple.com/zh-cn/102445)。
- Intel Mac 暂无打包版，可尝试[从源码运行](#从源码运行)。不同渠道、游戏版本及改动过的素材可能影响兼容性。

## 玩第一轮

1. 点菜单栏或托盘图标，选「开始专注」。新手有三包种子，冬天会收到防风草。每完整做完一轮，作物长一天。暂停可以继续，跳过专注不算一天。
2. 休息时点击水面抛竿，位置越靠下水越深。看到浮漂上方的 **！** 再点一下。钓到杂物会直接显示结果。
3. 出现竖条后，按住鼠标让绿条上升，松开让它下落。跟住小鱼直到进度满格。休息结束时，正在溜的鱼可以钓完。
4. 作物成熟会亮起金星。单击收获，双击农田打开「我的农田」。到商店的「出货箱」点「全部出货」，查看这一批的收成和渔获。

只想钓鱼时，空闲状态点「抛竿摸鱼」或「摸鱼一会儿」。临时钓鱼结束后回到空闲。计时支持 25+5、45+10、50+10 和自定义，专注 1–180 分钟，短休息 1–60 分钟。每四轮有一次长休息，默认 15 分钟。

| 桌面农田 | 收藏图鉴 |
| :---: | :---: |
| <img src="docs/media/farm.gif" alt="农田作物生长" width="300"> | <img src="docs/media/album.gif" alt="图鉴切换分类" width="340"> |
| **小镇商店** | **自定义时间** |
| <img src="docs/media/shop.gif" alt="购买钓具和种子" width="340"> | <img src="docs/media/dialog.gif" alt="修改专注和休息时长" width="300"> |

演示动图取自应用运行画面，具体文字和布局随版本及平台有所不同。Mac 使用 AppKit 菜单栏面板，Windows 使用 Qt 托盘菜单。

## 种田、图鉴与出货

- **农田**初始三格。防风草需要四轮专注成熟，跨季也能继续长。春夏秋每天首次种田会多送一包当季种子。冬季没有每日赠种，商店也不售种子。已有种子仍能种。钓鱼 3 级后可花 2,500g 扩建到六格。
- **换季**默认跟随现实月份，天气按日期在本机生成。Mac 点面板右上角季节按钮，Windows 打开「设置 → 钓鱼 → 季节」。切换季节可更改鱼种和商店的种子。
- **钓点**初始开放镇上河流、山顶湖、海边、煤矿森林河。收集 10 种鱼解锁秘密森林，20 种解锁沙漠。时段、天气、水深和等级也会影响渔获。规则参考原作，钓点对应表由项目维护。
- **图鉴**只统计本机鱼表与可解锁钓点共有的非传说鱼种。进度按不同鱼种计算，重复渔获只累计条数。旧存档中范围外的记录保留。收齐图鉴获得「钓鱼大师」。
- **浮漂**默认开放一款，其余随鱼类图鉴完成比例解锁。若本机有 38 种可收集鱼和 39 款浮漂，每收一条新鱼解锁一款，集齐后全部可选。没有浮漂图集时使用绘制的默认样式。
- **商店**有货物或金币后再找商店入口，Windows 菜单中可能显示「钓具店」。可以购买钓竿、鱼饵、配件和种子。渔获、作物和宝箱矿石默认暂存出货箱，可逐类卖出或一次结清。小票只计算这次出货，鱼价缺失时按难度估算。设置中可切换自动卖出、自动收获。

## 常用操作

| 操作 | Mac | Windows |
| --- | --- | --- |
| 隐藏或恢复水面 | ⌥⌘F | Ctrl+Alt+F |
| 在鼠标处打开菜单 | ⌥⌘M | Ctrl+Alt+M |
| 鼠标位于水面时快速隐藏 | Esc | Esc |
| 关闭图鉴、农田、商店 | Esc 或 ⌘W | Esc 或 Ctrl+W |

右键水面调整宽度和透明度，拖动上沿调整高度，双击上沿复位。全局快捷键在 Mac 上可能需要「系统设置 → 隐私与安全性 → 辅助功能」授权。仅在需要并信任应用时开启。Windows 快捷键若被占用，请使用托盘菜单。

## 排查问题与存档

- **找不到游戏**　Steam 的常见目录是 Mac 上的 `~/Library/Application Support/Steam/steamapps/common/Stardew Valley` 或 Windows 上的 `C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley`。也可设置环境变量 `DESKPOND_GAME_DIR` 指向安装目录。
- **更新后画面异常**　在设置中选「重新读取游戏素材」。游戏更新后如仍有异常，退出并重启应用。
- **旧版冬季空田**　若旧档显示领过新手包，却没有作物、库存种子或收获记录，升级后开始专注会重新发放。已有作物会保留。
- **提交反馈**　请附系统、芯片、游戏版本和渠道、DeskPond 版本、复现步骤及脱敏后的报错。Windows 日志为数据目录下的 `deskpond.log`。不要上传游戏文件、缓存或个人存档。

| 系统 | DeskPond 数据目录 |
| --- | --- |
| Mac | `~/Library/Application Support/DeskPond/` |
| Windows | `%APPDATA%\DeskPond\` |

`collection.json` 保存图鉴、金币、农田和出货箱，`prefs.json` 保存设置，`game_cache/` 是可重建的本机素材缓存。迁移或备份前先退出应用。

## 从源码运行

下载[源码](https://github.com/SimoneScoop/DeskPond/archive/refs/heads/main.zip)，解压后在项目根目录打开终端。推荐 Python 3.12，使用独立虚拟环境。

**macOS**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

**Windows**

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.venv\Scripts\python.exe run_win.pyw
```

开发时激活虚拟环境，运行 `bash selfcheck.sh`。未安装 PySide6 时本地会跳过 Qt 测试。可用 `python tests/test_qt_smoke.py` 单独运行。构建流程见 [GitHub Actions](.github/workflows/build.yml)。两端均检查核心逻辑、钓鱼流程和素材读取，Mac 另测 PyObjC、界面逻辑及签名，Windows 另测 Qt 和模拟游戏目录下的打包程序启动。

## 声明与许可

DeskPond 是非官方、非商业粉丝项目，与 ConcernedApe 没有关联，也未获其认可。Stardew Valley 及相关美术、字体和游戏数据属于其权利人。安装包不附带游戏原始素材文件，演示动图仅用于展示。请勿分发提取的游戏素材。

项目原创代码采用 [MIT 许可](LICENSE)。第三方解码器的来源与独立许可见 [NOTICE.md](NOTICE.md)。
