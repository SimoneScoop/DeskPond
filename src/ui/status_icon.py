# -*- coding: utf-8 -*-
"""Mac 菜单栏原版像素图标：彻底取代系统 Emoji，保留星露谷硬像素质感。

规则：
    空闲态：当前装备的原版像素浮漂（默认红白浮漂，在图鉴里换浮漂会同步更新）
    专注态：若农田里有正在生长的作物，显示该作物的原版像素图标；否则显示原版像素番茄
    摸鱼态：原版像素太阳鱼（回退到浮漂）
    暂停态：图标柔和半透明并在右下角叠两道极简像素暂停杠
    可选单色模板模式（menu_icon_mono）：自动随浅色 / 深色菜单栏反色
"""
import os

import Cocoa
from Cocoa import NSImage, NSMakeRect

from .. import gamecontent, pomodoro
from ..gamecontent import png as _png
from . import common as C

ICON_SIZE = 20.0
CONTENT_MAX = 17.5          # 裁掉原图四周全透明空白后，把有效像素撑满 17.5pt（在 22pt 菜单栏里饱满锐利）

# 1.5 无浮漂表或测试假缓存时的 12×12 像素点阵兜底
_FALLBACK_MAPS = {
    "bobber": (
        "....oooo....",
        "...orrrro...",
        "..orrrrrro..",
        "..orrrrrro..",
        "..orrrrrro..",
        "..oooooooo..",
        "..owwwwwwo..",
        "..owwwwwwo..",
        "...owwwwo...",
        "....oooo....",
        ".....oo.....",
        "............",
    ),
    "tomato": (
        ".....gg.....",
        "...gggggg...",
        "..ggrrrrgg..",
        "..orrrrrro..",
        ".orrrwwrrro.",
        ".orrrwrrrro.",
        ".orrrrrrrro.",
        ".orrrrrrrro.",
        "..orrrrrro..",
        "...orrrro...",
        "....oooo....",
        "............",
    ),
    "fish": (
        ".....oooo...",
        "...ooyyyyoo.",
        "..oyyyyyyyyo",
        "ooyyykyyyyyo",
        "oyoyyyyyyyyo",
        "oooyyyyyyyo.",
        "..oyyyyyyo..",
        "...ooyyoo...",
        ".....oo.....",
        "............",
        "............",
        "............",
    ),
}
_FALLBACK_COLORS = {
    "o": (70, 32, 24),
    "r": (222, 62, 46),
    "w": (248, 244, 232),
    "g": (64, 148, 56),
    "y": (238, 178, 52),
    "k": (42, 28, 24),
}

_cache = {}


def clear_cache():
    _cache.clear()


def active_bobber_index(app):
    """当前应展示在菜单栏的浮漂编号（随机模式用经典 0 号红白浮漂）。"""
    sess = getattr(app, "session", None)
    if sess is None:
        return 0
    pref = getattr(sess, "bobber_pref", 0)
    count = getattr(sess, "bobber_count", 1) or 1
    if pref == "random":
        return 0
    try:
        idx = int(pref)
    except (TypeError, ValueError):
        return 0
    return idx if 0 <= idx < count else 0


def active_crop_harvest(app):
    """农田里第一块正在生长（或已成熟）作物的收获物 id，没有返回 None。"""
    if not app._farm_on():
        return None
    farm = getattr(app, "farm", None)
    if farm is None:
        return None
    for i in range(farm.size):
        info = farm.info(i)
        if info is not None:
            return info["harvest"]
    return None


def pick_spec(app):
    """决定当前菜单栏图标：(kind, 图片路径或 None, 兜底像素画名)。"""
    phase = app.pomo.phase
    if phase == pomodoro.FOCUS:
        crop_id = active_crop_harvest(app)
        if crop_id:
            p = gamecontent.junk_icon_path(crop_id)
            if os.path.isfile(p):
                return ("crop", p, "tomato")
        p = gamecontent.ui_path("tomato")
        return ("tomato", p if os.path.isfile(p) else None, "tomato")

    if phase in (pomodoro.BREAK, pomodoro.LONG_BREAK):
        p = gamecontent.fish_icon_path("145")
        if os.path.isfile(p):
            return ("fish", p, "fish")
        idx = active_bobber_index(app)
        p = gamecontent.ui_path("bobber_icon_%d" % idx)
        return ("fish", p if os.path.isfile(p) else None, "fish")

    # 空闲态：当前装备的原版像素浮漂
    idx = active_bobber_index(app)
    p = gamecontent.ui_path("bobber_icon_%d" % idx)
    if not os.path.isfile(p):
        p = gamecontent.ui_path("bobber_icon_0")
    return ("bobber", p if os.path.isfile(p) else None, "bobber")


def format_title(pomo, now):
    """菜单栏右侧文字：空闲时不占字宽，专注/摸鱼时只留干净的等宽数字倒计时（零 Emoji）。"""
    if pomo.phase == pomodoro.IDLE:
        return ""
    secs = int(max(0.0, pomo.remaining(now)) + 0.999)
    mm, ss = divmod(secs, 60)
    return " %02d:%02d" % (mm, ss)


def _draw_fallback(name, fraction=1.0):
    grid = _FALLBACK_MAPS.get(name) or _FALLBACK_MAPS["bobber"]
    step = 1.0
    ox = (ICON_SIZE - len(grid[0]) * step) / 2.0
    oy = (ICON_SIZE - len(grid) * step) / 2.0
    h = len(grid)
    for row_i, row in enumerate(grid):
        for col_i, ch in enumerate(row):
            rgb = _FALLBACK_COLORS.get(ch)
            if rgb is not None:
                # NSImage 默认坐标 y 向上
                C.fill_rect(ox + col_i * step, oy + (h - 1 - row_i) * step, step, step, rgb, fraction)


def _draw_pause_badge(mono=False):
    """暂停态在右下角叠两道精致像素竖杠，取代刺眼的 ⏸ Emoji。"""
    bar_rgb = (0, 0, 0) if mono else (255, 246, 224)
    edge_rgb = (0, 0, 0) if mono else (86, 22, 12)
    for x in (12.5, 16.0):
        if not mono:
            C.fill_rect(x - 0.5, 1.0, 3.0, 7.0, edge_rgb, 0.95)
        C.fill_rect(x, 1.5, 2.0, 6.0, bar_rgb, 1.0)


def _tight_bbox(w, h, rgba):
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if rgba[(y * w + x) * 4 + 3] > 20:
                min_x, min_y = min(min_x, x), min(min_y, y)
                max_x, max_y = max(max_x, x), max(max_y, y)
    if max_x < min_x:
        return None
    return min_x, min_y, max_x, max_y


def _draw_tight_png(path, fraction=1.0, mono=False):
    """裁掉 16×16 原版贴图四周透明留白后，等比硬像素撑满菜单栏（解决原版浮漂只有 8×9 显太小的问题）。"""
    try:
        w, h, rgba = _png.read_rgba(path)
    except Exception:
        return False
    box = _tight_bbox(w, h, rgba)
    if box is None:
        return False
    min_x, min_y, max_x, max_y = box
    bw, bh = max_x - min_x + 1, max_y - min_y + 1
    # 尽量取 0.5 的倍数（Retina 2x 下就是整数物理像素），边缘如刀切般锐利
    raw_step = CONTENT_MAX / float(max(bw, bh))
    step = max(1.0, int(raw_step * 2.0) / 2.0)
    ox = round((ICON_SIZE - bw * step) / 2.0 * 2.0) / 2.0
    oy = round((ICON_SIZE - bh * step) / 2.0 * 2.0) / 2.0
    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            i = (y * w + x) * 4
            r, g, b, a = rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]
            if a <= 20:
                continue
            dx = ox + (x - min_x) * step
            dy = oy + (max_y - y) * step
            if mono:
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                alpha = (0.28 if lum > 195 else (0.72 if lum > 115 else 1.0)) * (a / 255.0) * fraction
                C.fill_rect(dx, dy, step, step, (0, 0, 0), alpha)
            else:
                C.fill_rect(dx, dy, step, step, (r, g, b), (a / 255.0) * fraction)
    return True


def render(path, fallback_key, paused=False, mono=False):
    """渲染 20×20 饱满锐利硬像素 NSImage，带缓存。"""
    key = (path, fallback_key, bool(paused), bool(mono))
    if key in _cache:
        return _cache[key]

    src = C.image(path) if path else None
    img = NSImage.alloc().initWithSize_((ICON_SIZE, ICON_SIZE))
    img.lockFocus()
    try:
        C.pixel_mode()
        frac = 0.45 if paused else 1.0
        if path and _draw_tight_png(path, frac, mono=mono):
            pass
        elif src is not None:
            src.drawInRect_fromRect_operation_fraction_(
                NSMakeRect(1.0, 1.0, ICON_SIZE - 2.0, ICON_SIZE - 2.0),
                Cocoa.NSZeroRect, C.SOURCE_OVER, frac)
            if mono:
                C.color((0, 0, 0), 1.0).set()
                Cocoa.NSRectFillUsingOperation(NSMakeRect(0, 0, ICON_SIZE, ICON_SIZE), C.SOURCE_IN)
        else:
            _draw_fallback(fallback_key, frac)
            if mono:
                C.color((0, 0, 0), 1.0).set()
                Cocoa.NSRectFillUsingOperation(NSMakeRect(0, 0, ICON_SIZE, ICON_SIZE), C.SOURCE_IN)
        if paused:
            _draw_pause_badge(mono=mono)
    finally:
        img.unlockFocus()

    img.setTemplate_(bool(mono))
    _cache[key] = img
    return img


def for_app(app, mono=False):
    """直接为当前 App 状态生成菜单栏像素图标。"""
    _, path, fallback = pick_spec(app)
    return render(path, fallback, paused=app.pomo.paused, mono=mono)
