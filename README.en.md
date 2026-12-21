<div align="center">

# DeskPond

**Grow crops while you focus. Catch fish on your break.**

Each completed focus session moves your farm forward one day. When your break starts, a pond rises along the bottom of your desktop.

[Download](https://github.com/SimoneScoop/DeskPond/releases/latest) · [中文](README.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/SimoneScoop/DeskPond/issues)

<img src="docs/media/fishing.gif" width="700" alt="Cast into a pond on the desktop, wait for an exclamation mark and follow the fish with the green bar">

</div>

DeskPond is a desktop Pomodoro timer. By default, you focus for 25 minutes and fish for five. You can also open the pond whenever you want a quick break.

> **You need your own installed desktop copy of Stardew Valley.** DeskPond reads graphics, fonts and data from local game files. You can leave the game closed. No SMAPI installation is needed. DeskPond stores its farm, collection and gold separately from your game saves. This unofficial fan project currently has a primarily Simplified Chinese interface.

## Download and launch

Choose the ZIP for your computer under **Assets** on the [latest release](https://github.com/SimoneScoop/DeskPond/releases/latest). Both packages include their runtime. The Source code archives are for developers.

| Computer | File | First launch |
| --- | --- | --- |
| Windows 10 or 11, x64 | [DeskPond-Windows.zip](https://github.com/SimoneScoop/DeskPond/releases/latest/download/DeskPond-Windows.zip) | Extract the whole archive. Open the DeskPond folder and run DeskPond.exe. Keep the _internal directory beside it. Look for the bobber in the system tray, including hidden icons. |
| Mac with Apple silicon | [DeskPond-macOS.zip](https://github.com/SimoneScoop/DeskPond/releases/latest/download/DeskPond-macOS.zip) | Unzip, open the DeskPond folder and move DeskPond.app to Applications. Launch it and look in the menu bar. There is no Dock icon. |

- **First run** can take a little while as DeskPond builds its cache. If prompted, select the game directory or its Content folder. A phone or console installation alone cannot supply these files.
- **Updating** works best with the old app closed. Extract the Windows package into a new folder or replace the Mac app. Keep your separate data directory and back up important saves.
- **Security prompts** vary by computer. The Mac app has an ad hoc signature and is not notarized. The Windows executable has no publisher certificate. Verify the source, release and SHA-256 digest before running. If you see a damage or malware warning, stop and report the exact message. See [Apple’s guidance](https://support.apple.com/en-us/102445).
- Intel Mac users can try [running from source](#run-from-source). Compatibility can vary across game versions, storefronts and modified installations.

## Your first session

1. Click the menu bar or tray icon and choose **开始专注** (Start focus). You get three starter seed packets, including parsnips if you start in winter. Completing a session advances crops one day. Skipping it does not.
2. During your break, click the pond to cast. Click lower for deeper water. Click again when **!** appears. Trash and algae come up immediately.
3. Hold the mouse button to raise the green bar and release to lower it. Keep the fish inside until the meter fills. You can finish reeling in a fish if the break expires.
4. Click a mature crop marked with a gold star to harvest it. Double-click the farm to open **我的农田** (My farm). In the shop, open **出货箱** (Shipping bin) and click **全部出货** (Ship all) for a receipt.

From idle, choose **抛竿摸鱼** or **摸鱼一会儿** for a standalone fishing break. The timer returns to idle afterwards. Presets are 25+5, 45+10 and 50+10 minutes. Custom focus sessions run for 1–180 minutes and short breaks for 1–60 minutes. Every fourth break is longer, 15 minutes by default.

| Desktop farm | Collection |
| :---: | :---: |
| <img src="docs/media/farm.gif" alt="Crops growing on the desktop" width="300"> | <img src="docs/media/album.gif" alt="Browsing the collection" width="340"> |
| **Town shop** | **Custom timer** |
| <img src="docs/media/shop.gif" alt="Shopping for equipment and seeds" width="340"> | <img src="docs/media/dialog.gif" alt="Changing timer durations" width="300"> |

The demonstrations show the app in use. Labels and layouts vary by version and platform. The Mac menu bar panel uses AppKit. The Windows tray interface uses Qt.

## Farm, collection and shipping

- **Farming.** Start with three plots. Parsnips mature after four completed sessions. Growing crops survive season changes. The first farming session of the day in spring, summer or fall grants one extra packet. Winter has no daily seed gift or seed sales, but you can plant seeds you own. At fishing level 3 you can expand to six plots for 2,500g.
- **Seasons.** The season follows your local calendar by default. Weather is generated locally each day. Choose the season button at the top right of the Mac panel, or Settings → Fishing → Season (设置 → 钓鱼 → 季节) on Windows. Switching seasons changes fish availability and seed sales.
- **Spots.** Start at the town river, mountain lake, ocean or forest river. Catch 10 distinct species to unlock the Secret Woods and 20 for the desert. Time, weather, depth and level affect catches. DeskPond maintains its own location lists and adapts the fishing rules.
- **Collection.** Only non-legendary fish present in your game files and reachable through DeskPond’s spots count toward completion. Repeat catches add to your catch history. Older records outside that set stay in your save. Complete the album for the Fishing Master title.
- **Bobbers.** Start with one style. The rest unlock in proportion to album completion. With 38 collectible species and 39 styles, each new species unlocks one style. Complete the album to unlock every available style. A drawn bobber is used if the game has no style sheet.
- **Shop.** Look for the shop after earning gold or putting a catch in the bin. On Windows it can be labelled 钓具店. Buy rods, bait, tackle and seeds. Fish, crops and treasure minerals go into the bin by default. Sell one stack or ship the whole batch. Each receipt covers that shipment. Missing fish prices are estimated from difficulty. Automatic sales and harvesting are optional.

## Shortcuts

| Action | Mac | Windows |
| --- | --- | --- |
| Hide or restore the pond | ⌥⌘F | Ctrl+Alt+F |
| Open controls at the pointer | ⌥⌘M | Ctrl+Alt+M |
| Hide while pointing at the pond | Esc | Esc |
| Close a collection, farm or shop window | Esc or ⌘W | Esc or Ctrl+W |

Right-click the pond to adjust width or opacity. Drag its top edge to resize or double-click to reset. Global shortcuts may require Accessibility permission on Mac. Grant it only if you need the shortcuts and trust the app. Use the Windows tray menu if a shortcut is already taken.

## Troubleshooting and data

- **Game not found.** Common Steam paths are `~/Library/Application Support/Steam/steamapps/common/Stardew Valley` on Mac and `C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley` on Windows. You can set `DESKPOND_GAME_DIR` to the installation directory.
- **Stale images.** Choose 重新读取游戏素材 (Reload game assets) in settings, then restart if necessary.
- **Empty winter farm from v2.0.0.** If the starter gift was marked claimed but the save has no planted crops, seeds or harvest history, start a focus session after upgrading to receive a replacement.
- **Bug reports.** Include the OS and chip, game version and store, DeskPond version, steps and redacted errors. Windows writes `deskpond.log` in the data directory. Keep game files, caches and personal saves private.

| System | Data directory |
| --- | --- |
| macOS | `~/Library/Application Support/DeskPond/` |
| Windows | `%APPDATA%\DeskPond\` |

Close the app before backing up or moving your data. The file `collection.json` contains your album, farm, gold and shipping bin. Preferences live in `prefs.json`. The local `game_cache/` directory can be rebuilt.

## Run from source

Extract the [source archive](https://github.com/SimoneScoop/DeskPond/archive/refs/heads/main.zip) and open a terminal in its root directory. Python 3.12 and a virtual environment are recommended.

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

Activate the environment and run `bash selfcheck.sh`. Local checks skip Qt when PySide6 is missing. Run `python tests/test_qt_smoke.py` separately for Qt. The [build workflow](.github/workflows/build.yml) checks core logic, sessions and asset loading on both systems. Mac jobs also check PyObjC, UI logic and signatures. Windows jobs test Qt and start the packaged executable with a simulated game folder.

## Credits and license

DeskPond is an unofficial, non-commercial fan project. It is not affiliated with or endorsed by ConcernedApe. Stardew Valley and its graphics, fonts and game data belong to their respective rights holders. The packages omit original game asset files. Demo recordings illustrate the interface. Please do not redistribute extracted game assets.

Original project code is available under the [MIT license](LICENSE). See [NOTICE.md](NOTICE.md) for the third-party decoder and its separate licensing terms.
