# -*- coding: utf-8 -*-
"""Mac 版星露谷木框 HUD Popover：与图鉴、小镇商店、我的农田 100% 统一视觉语言与字体。

层级设计原则（与原版星露谷菜单一致）：
    - 外层容器：原版九宫格羊皮纸大框（draw_box9 scale=3）
    - 纯展示信息：直接呼吸在羊皮纸或柔和浅色带上，用暖棕细线分隔，不套多余重框
    - 可交互按钮与入口：统一穿原版九宫格小木框（draw_box9 scale=2），选中态配星露谷金线
    - 全部中文与副标统一走原版清晰位图字体（C.draw_text），大号时钟与 6 格金币槽用清晰像素点阵数字
"""
import math
import time

import objc
from Cocoa import NSEvent, NSMakeRect, NSScreen, NSTrackingArea, NSView

from .. import pomodoro
from ..gamecontent import fish_icon_path, junk_icon_path, ui_path
from . import common as C
from . import hud_model as HM
from . import menu_model as MM
from . import motion as M

W = HM.W
PAD = HM.PAD
INNER_W = HM.INNER_W
POPUP_LEVEL = 25                        # NSStatusWindowLevel：稳稳盖过普通窗口，紧贴菜单栏下方
TRACKING = 0x01 | 0x02 | 0x80 | 0x200   # 进出 + 移动 + 一直生效 + 跟随可见区域
MOUSE_DOWN_MASK = (1 << 1) | (1 << 3)
KEY_ESC = 53

# MARK: 像素小图标点阵（天气 / 季节章 / 金币 G / 清晰像素数字）

_WEATHER_PIXELS = {
    "sunny": (
        "....yy....",
        ".y..yy..y.",
        "..yyyyyy..",
        ".yyoooooy.",
        "yyooooooyy",
        "yyooooooyy",
        ".yyoooooy.",
        "..yyyyyy..",
        ".y..yy..y.",
        "....yy....",
    ),
    "rainy": (
        "...cccc...",
        "..cccccc..",
        ".cccccccc.",
        "cccccccccc",
        ".bbbbbbbb.",
        "..........",
        "..d..d..d.",
        ".d..d..d..",
        "....d..d..",
        "...d......",
    ),
    "snow": (
        "....ss....",
        ".s..ss..s.",
        "..s.ss.s..",
        "...ssss...",
        "ssssssssss",
        "...ssss...",
        "..s.ss.s..",
        ".s..ss.s..",
        "....ss....",
        "..........",
    ),
}
_WEATHER_PALETTE = {
    "y": (228, 138, 18),
    "o": (255, 224, 92),
    "c": (162, 188, 214),
    "b": (112, 144, 178),
    "d": (62, 124, 192),
    "s": (106, 152, 200),
}

_SEASON_BADGE = {
    "spring": ((124, 190, 74), (255, 168, 188)),
    "summer": ((240, 172, 36), (255, 232, 118)),
    "fall":   ((212, 94, 42),  (248, 172, 68)),
    "winter": ((118, 168, 216), (236, 246, 255)),
}

_G_COIN = (
    "..ooooo..",
    ".ogggggo.",
    "ogyyyyygo",
    "ogyoooygo",
    "ogyo..ygo",
    "ogyo.oygo",
    "ogyoooygo",
    ".ogggggo.",
    "..ooooo..",
)
_G_PALETTE = {
    "o": (112, 52, 16),
    "g": (232, 162, 26),
    "y": (255, 234, 128),
}

# 4×6 清晰 RPG 像素数字（仅用于大号倒计时和 6 格原版金币槽）
_DIGITS = {
    "0": (".xx.", "x..x", "x..x", "x..x", "x..x", ".xx."),
    "1": ("..x.", ".xx.", "..x.", "..x.", "..x.", ".xxx"),
    "2": (".xx.", "x..x", "..x.", ".x..", "x...", "xxxx"),
    "3": ("xxx.", "...x", ".xx.", "...x", "...x", "xxx."),
    "4": ("x..x", "x..x", "xxxx", "...x", "...x", "...x"),
    "5": ("xxxx", "x...", "xxx.", "...x", "...x", "xxx."),
    "6": (".xx.", "x...", "xxx.", "x..x", "x..x", ".xx."),
    "7": ("xxxx", "...x", "..x.", ".x..", ".x..", ".x.."),
    "8": (".xx.", "x..x", ".xx.", "x..x", "x..x", ".xx."),
    "9": (".xx.", "x..x", ".xxx", "...x", "..x.", ".xx."),
    ":": ("....", ".x..", "....", "....", ".x..", "...."),
}


def _draw_grid(grid, palette, x, y, step=2.0, alpha=1.0):
    for ri, row in enumerate(grid):
        for ci, ch in enumerate(row):
            rgb = palette.get(ch)
            if rgb is not None:
                C.fill_rect(x + ci * step, y + ri * step, step, step, rgb, alpha)


def _draw_pixel_digits(text, x, y, step, rgb, shadow_rgb=(228, 174, 118)):
    cur_x = x
    for ch in text:
        pat = _DIGITS.get(ch)
        if pat is None:
            cur_x += step * 3
            continue
        cw = 2 if ch == ":" else 4
        if shadow_rgb is not None:
            for ri, row in enumerate(pat):
                for ci, c in enumerate(row):
                    if c == "x":
                        C.fill_rect(cur_x + ci * step + max(1.0, step * 0.5),
                                    y + ri * step + max(1.0, step * 0.5),
                                    step, step, shadow_rgb)
        for ri, row in enumerate(pat):
            for ci, c in enumerate(row):
                if c == "x":
                    C.fill_rect(cur_x + ci * step, y + ri * step, step, step, rgb)
        cur_x += (cw + 1) * step


def _pixel_digits_width(text, step):
    w = 0.0
    for i, ch in enumerate(text):
        cw = 2 if ch == ":" else 4
        w += cw * step
        if i < len(text) - 1:
            w += step
    return w


def _draw_clipped_px(px, py, pw, ph, rgb, alpha, bx0, by0, bx1, by1):
    """在状态槽矩形内裁剪绘制单个像素块，保证飘落粒子绝不溢出边界。"""
    x0 = max(bx0, px)
    y0 = max(by0, py)
    x1 = min(bx1, px + pw)
    y1 = min(by1, py + ph)
    if x1 > x0 and y1 > y0:
        C.fill_rect(x0, y0, x1 - x0, y1 - y0, rgb, alpha)


def _draw_petal(cx, cy, flip, bx0, by0, bx1, by1, alpha=0.92):
    """星露谷春樱像素花瓣（饱满清晰的 6×5 像素斜瓣，双色粉嫩高光 + 深粉底边）。"""
    main = (242, 126, 166)
    hi = (255, 208, 226)
    edge = (206, 86, 128)
    cx, cy = round(cx), round(cy)
    if flip:
        _draw_clipped_px(cx + 2, cy, 4, 2, hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx, cy + 2, 6, 2, main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 2, cy + 4, 4, 2, edge, alpha * 0.9, bx0, by0, bx1, by1)
    else:
        _draw_clipped_px(cx, cy, 4, 2, hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx, cy + 2, 4, 4, main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 4, cy + 2, 2, 4, edge, alpha * 0.9, bx0, by0, bx1, by1)


def _draw_leaf(cx, cy, tone, flip, bx0, by0, bx1, by1, alpha=0.92):
    """星露谷秋季枫叶 / 银杏像素落叶（6×6 清晰轮廓，红/橙/金三色带叶梗）。"""
    palettes = (
        ((204, 62, 34), (242, 124, 68), (138, 36, 18)),
        ((228, 112, 34), (252, 182, 82), (156, 68, 18)),
        ((214, 148, 36), (250, 210, 98), (148, 92, 20)),
    )
    main, hi, stem = palettes[tone % 3]
    cx, cy = round(cx), round(cy)
    if flip:
        _draw_clipped_px(cx + 2, cy, 4, 2, hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx, cy + 2, 6, 2, main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 2, cy + 4, 4, 2, main, alpha * 0.92, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 6, cy + 2, 2, 2, stem, alpha, bx0, by0, bx1, by1)
    else:
        _draw_clipped_px(cx, cy, 2, 2, stem, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 2, cy + 2, 4, 4, main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 2, cy + 2, 2, 2, hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 6, cy + 2, 2, 2, main, alpha * 0.9, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 4, cy + 6, 2, 2, main, alpha * 0.88, bx0, by0, bx1, by1)


def _draw_butterfly(cx, cy, wing_up, tone, bx0, by0, bx1, by1, alpha=0.92):
    """星露谷夏日像素小蝴蝶（2 帧柔和扇翅，一眼点亮夏晴天窗）。"""
    body = (112, 62, 28)
    wings = (
        ((246, 178, 52), (255, 232, 136)),   # 暖金粉蝶
        ((118, 184, 232), (204, 238, 255)),  # 晴空蓝蝶
    )
    w_main, w_hi = wings[tone % 2]
    cx, cy = round(cx), round(cy)
    if wing_up:
        _draw_clipped_px(cx, cy, 3, 4, w_main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 5, cy, 3, 4, w_main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 1, cy + 1, 2, 2, w_hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 5, cy + 1, 2, 2, w_hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 3, cy + 2, 2, 4, body, alpha, bx0, by0, bx1, by1)
    else:
        _draw_clipped_px(cx + 1, cy + 2, 2, 4, w_main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 5, cy + 2, 2, 4, w_main, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 1, cy + 2, 2, 2, w_hi, alpha, bx0, by0, bx1, by1)
        _draw_clipped_px(cx + 3, cy + 1, 2, 5, body, alpha, bx0, by0, bx1, by1)


def _draw_ambient_weather(x, y, w, h, season, weather, t):
    """顶部状态槽里的星露谷像素飘落层（花瓣 / 枫叶 / 蝴蝶暖光 / 斜雨丝 / 飘雪）。

    全部使用确定性黄金比例分布，不产生运行时对象分配，且在「减少动态效果」时自动定格为美观静帧。
    """
    bx0, by0, bx1, by1 = x + 1, y + 1, x + w - 1, y + h - 1
    iw = max(1.0, bx1 - bx0)
    ih = max(1.0, by1 - by0)

    if weather == "rainy":
        rain_main = (66, 120, 178)
        rain_tip = (132, 180, 224)
        splash_c = (86, 138, 192)
        for i in range(18):
            u = ((i * 0.6180339 + 0.04) % 1.0)
            phase = (i * 0.31 + t * (1.28 + (i % 3) * 0.22)) % 1.0
            py = by0 - 12 + phase * (ih + 16)
            px = bx0 + ((u * iw - phase * 22.0) % iw)
            a = 0.82 if (i % 2 == 0) else 0.62
            _draw_clipped_px(round(px + 3), round(py), 2, 4, rain_tip, a * 0.8, bx0, by0, bx1, by1)
            _draw_clipped_px(round(px + 2), round(py + 3), 2, 5, rain_main, a, bx0, by0, bx1, by1)
            _draw_clipped_px(round(px + 1), round(py + 7), 2, 5, rain_main, a * 0.92, bx0, by0, bx1, by1)
            _draw_clipped_px(round(px), round(py + 11), 2, 3, rain_main, a * 0.78, bx0, by0, bx1, by1)
            if phase > 0.84:
                sp = (phase - 0.84) / 0.16
                sa = (1.0 - sp) * 0.82
                sx = round(bx0 + ((u * iw - 22.0) % iw))
                spread = int(round(1 + sp * 4))
                _draw_clipped_px(sx - spread, by1 - 3, 2, 2, splash_c, sa, bx0, by0, bx1, by1)
                _draw_clipped_px(sx + spread, by1 - 3, 2, 2, splash_c, sa, bx0, by0, bx1, by1)
        if season == "spring":
            for i in range(4):
                px = bx0 + (((i * 0.27 + 0.15) * iw + t * 14.0 + math.sin(t * 2.1 + i) * 7.0) % iw)
                py = by0 + (((i * 0.37 + 0.12) * ih + t * 13.0) % ih)
                _draw_petal(px, py, int(t * 2 + i) % 2 == 0, bx0, by0, bx1, by1, alpha=0.82)
        elif season == "fall":
            for i in range(4):
                px = bx0 + (((i * 0.26 + 0.12) * iw + t * 13.0 + math.sin(t * 1.9 + i * 1.7) * 8.0) % iw)
                py = by0 + (((i * 0.35 + 0.14) * ih + t * 12.0) % ih)
                _draw_leaf(px, py, i, int(t * 2 + i) % 2 == 0, bx0, by0, bx1, by1, alpha=0.84)
        return

    if weather == "snow":
        halo = (118, 156, 196)
        white = (255, 255, 255)
        for i in range(18):
            u = ((i * 0.6180339 + 0.03) % 1.0)
            speed = 9.5 + (i % 4) * 3.0
            sway = math.sin(t * (1.4 + (i % 3) * 0.35) + i * 1.9) * (6.0 + (i % 3) * 2.0)
            px = bx0 + ((u * iw + t * 4.0 + sway) % iw)
            py = by0 + (((i * 0.27 + 0.06) * ih + t * speed) % ih)
            rx, ry = round(px), round(py)
            if i % 3 == 0:
                _draw_clipped_px(rx + 2, ry - 1, 2, 8, halo, 0.62, bx0, by0, bx1, by1)
                _draw_clipped_px(rx - 1, ry + 2, 8, 2, halo, 0.62, bx0, by0, bx1, by1)
                _draw_clipped_px(rx + 2, ry, 2, 6, white, 0.98, bx0, by0, bx1, by1)
                _draw_clipped_px(rx, ry + 2, 6, 2, white, 0.98, bx0, by0, bx1, by1)
            else:
                sz = 3 if (i % 2 == 0) else 2
                _draw_clipped_px(rx - 1, ry, sz + 2, sz, halo, 0.48, bx0, by0, bx1, by1)
                _draw_clipped_px(rx, ry - 1, sz, sz + 2, halo, 0.40, bx0, by0, bx1, by1)
                _draw_clipped_px(rx, ry, sz, sz, white, 0.96, bx0, by0, bx1, by1)
        return

    if season == "spring":
        for i in range(14):
            u = ((i * 0.6180339 + 0.03) % 1.0)
            vx = 14.0 + (i % 3) * 4.0
            vy = 10.0 + (i % 4) * 2.5
            sway = math.sin(t * 1.8 + i * 1.7) * 5.0
            px = bx0 + ((u * iw + t * vx + sway) % iw)
            py = by0 + (((i * 0.29 + 0.05) * ih + t * vy) % ih)
            flip = int(t * 2.2 + i) % 2 == 0
            _draw_petal(px, py, flip, bx0, by0, bx1, by1, alpha=0.94 if (i % 2 == 0) else 0.78)
    elif season == "fall":
        for i in range(13):
            u = ((i * 0.6180339 + 0.06) % 1.0)
            vx = 11.0 + (i % 3) * 3.5
            vy = 9.0 + (i % 4) * 2.4
            sway = math.sin(t * 1.5 + i * 2.1) * 7.0
            px = bx0 + ((u * iw + t * vx + sway) % iw)
            py = by0 + (((i * 0.31 + 0.05) * ih + t * vy) % ih)
            flip = int(t * 1.9 + i) % 2 == 0
            _draw_leaf(px, py, i, flip, bx0, by0, bx1, by1, alpha=0.92 if (i % 2 == 0) else 0.76)
    elif season == "summer":
        seed_c = (182, 126, 48)
        fluff = (255, 252, 236)
        glow_c = (238, 162, 34)
        # 2 只星露谷夏日像素小彩蝶（在右侧天窗空白区轻盈飞舞）
        for b_i in range(2):
            bx = bx0 + iw * (0.58 + b_i * 0.24) + math.sin(t * (1.2 + b_i * 0.3) + b_i * 2.1) * 16.0
            by = by0 + ih * (0.46 + b_i * 0.14) + math.cos(t * (2.2 + b_i * 0.4) + b_i) * 7.0
            _draw_butterfly(bx, by, int(t * 6.0 + b_i) % 2 == 0, b_i, bx0, by0, bx1, by1, alpha=0.92)
        # 11 颗蒲公英小絮 + 暖金阳光微尘
        for i in range(11):
            u = ((i * 0.6180339 + 0.05) % 1.0)
            vx = 10.0 + (i % 3) * 3.0
            bob = math.sin(t * 1.6 + i * 1.8) * 5.0
            px = bx0 + ((u * iw + t * vx) % iw)
            py = by0 + (((i * 0.33 + 0.12) * ih + bob) % ih)
            rx, ry = round(px), round(py)
            if i < 6:
                _draw_clipped_px(rx - 1, ry, 6, 2, seed_c, 0.35, bx0, by0, bx1, by1)
                _draw_clipped_px(rx, ry, 4, 2, fluff, 0.96, bx0, by0, bx1, by1)
                _draw_clipped_px(rx + 1, ry - 2, 2, 2, fluff, 0.88, bx0, by0, bx1, by1)
                _draw_clipped_px(rx + 1, ry + 2, 2, 4, seed_c, 0.86, bx0, by0, bx1, by1)
            else:
                pulse = 0.55 + 0.38 * (0.5 + 0.5 * math.sin(t * 2.4 + i * 1.3))
                _draw_clipped_px(rx, ry, 4, 4, glow_c, pulse, bx0, by0, bx1, by1)
                _draw_clipped_px(rx + 1, ry + 1, 2, 2, fluff, min(1.0, pulse + 0.2), bx0, by0, bx1, by1)
    else:
        halo = (124, 158, 194)
        white = (255, 255, 255)
        for i in range(11):
            u = ((i * 0.6180339 + 0.07) % 1.0)
            sway = math.sin(t * 1.2 + i * 1.6) * 4.0
            px = bx0 + ((u * iw + t * 3.0 + sway) % iw)
            py = by0 + (((i * 0.33 + 0.08) * ih + t * (6.5 + (i % 3) * 2.0)) % ih)
            rx, ry = round(px), round(py)
            _draw_clipped_px(rx, ry + 1, 5, 2, halo, 0.56, bx0, by0, bx1, by1)
            _draw_clipped_px(rx + 1, ry, 2, 5, halo, 0.56, bx0, by0, bx1, by1)
            _draw_clipped_px(rx + 1, ry + 1, 2, 2, white, 0.96, bx0, by0, bx1, by1)


def _draw_divider(x, y, w):
    """与商店窗口一致的轻盈暖棕细分隔线。"""
    C.fill_rect(x, y, w, 1, C.C_EDGE_INNER)


def page_height(snap, season_open=False, settings_tab="general"):
    """按当前页面和状态精确计算卡片总高度（通透轻层级，无多余留白）。"""
    page = snap["page"]
    if page == "spots":
        n = len(snap["spots"])
        h = PAD + 34 + n * 40 - 4
        if snap["bobber_total"] and snap["bobber_count"] > 1:
            h += 44
        return h + PAD
    if page == "settings":
        # 5B：偏好设置双标签瘦身（常用 / 界面与快捷），两页高度几乎齐平
        if settings_tab == "display":
            return PAD + 34 + 34 + 4 * 34 + 6 + 34 + 14 + 32 + PAD
        return PAD + 34 + 34 + 5 * 34 + 6 + 34 + PAD
    # main 主页：天气状态带(80) + [展开季节条(36)] + 钓点行(42) + 核心节奏区 + 三格入口 + 提示 + 细脚
    y = PAD + 80 + (36 if season_open else 0) + 10 + 42 + 12
    if snap["phase"] == pomodoro.IDLE:
        y += 58 + 12
    else:
        y += 102 + 22 + 10
    y += 76 + 20 + 28 + PAD
    return y


class HudView(NSView):

    def initWithFrame_(self, frame):
        self = objc.super(HudView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.snap = None
        self.season_open = False
        self.settings_tab = "general"
        self.hits = []                # [(hit_id, kind, arg, (x, y, w, h), tip)]
        self.hover_id = None
        self.pressed_id = None
        self.hover_tip = ""
        self.display_gold = None      # 由控制器 Tween 驱动的平滑滚动金币值
        self.gold_glow = 0.0          # 金币到账时的柔和暖金脉冲 (0..1)
        self.display_progress = None  # 平滑进度条值
        self.ambient_t = 2.4          # 顶部栏天气/季节飘落相位（减少动态效果时定格于此帧）
        self.on_action = None
        self.textbox = C.image(ui_path("textbox"))
        self.star2 = C.image(ui_path("star_2"))
        self.arrow_l = C.image(ui_path("arrow_l"))
        self.arrow_r = C.image(ui_path("arrow_r"))
        self.tomato = C.image(ui_path("tomato"))
        self.water = C.image(ui_path("water"))
        self.weather_badges = {
            k: C.image(ui_path("weather_" + k)) for k in ("sunny", "rainy", "snow")
        }
        self.season_badges = {
            k: C.image(ui_path("season_" + k)) for k in ("spring", "summer", "fall", "winter")
        }
        try:
            area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
                frame, TRACKING, self, None)
            self.addTrackingArea_(area)
        except Exception:
            pass
        return self

    def isFlipped(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    def acceptsFirstResponder(self):
        return True

    def keyDown_(self, event):
        try:
            if event.keyCode() == KEY_ESC and self.on_action:
                self.on_action("esc", None)
        except Exception:
            pass

    @objc.python_method
    def _find_hit(self, p):
        for hit_id, kind, arg, (x, y, w, h), tip in reversed(self.hits):
            if x <= p.x <= x + w and y <= p.y <= y + h:
                return hit_id, kind, arg, tip
        return None, None, None, ""

    def mouseMoved_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        hit_id, _, _, tip = self._find_hit(p)
        if hit_id != self.hover_id or tip != self.hover_tip:
            self.hover_id = hit_id
            self.hover_tip = tip
            self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        if self.hover_id is not None or self.pressed_id is not None or self.hover_tip:
            self.hover_id = None
            self.pressed_id = None
            self.hover_tip = ""
            self.setNeedsDisplay_(True)

    def mouseDown_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        hit_id, kind, arg, _ = self._find_hit(p)
        self.pressed_id = hit_id
        self.setNeedsDisplay_(True)
        if kind and self.on_action:
            self.pressed_id = None
            self.on_action(kind, arg)

    def mouseUp_(self, event):
        if self.pressed_id is not None:
            self.pressed_id = None
            self.setNeedsDisplay_(True)

    # MARK: 原版统一控件绘制（与图鉴 / 小镇商店 / 对话框 100% 同源）

    @objc.python_method
    def _draw_box_btn(self, x, y, w, h, selected=False, hover=False, pressed=False, scale=2.0):
        """原版九宫格按钮框：选中态加底金线与暖光，悬停态柔和提亮，按下微沉 1px。"""
        dy = 1.0 if pressed else 0.0
        C.draw_box9(self.textbox, x, y + dy, w, h, scale=scale, fallback_step=2)
        inset = int(round(scale * 3))
        if selected:
            C.fill_rect(x + inset, y + inset + dy, w - inset * 2, h - inset * 2, (255, 240, 190), 0.45)
            C.fill_rect(x + inset + 4, y + h - inset - 2 + dy, w - (inset + 4) * 2, 2, C.C_EDGE_GOLD)
        elif hover:
            C.fill_rect(x + inset, y + inset + dy, w - inset * 2, h - inset * 2, (255, 244, 214), 0.35)

    @objc.python_method
    def _draw_pill(self, x, y, w, h, text, selected=False, hover=False, pressed=False, font_size=11.0):
        """轻盈的原版选项胶囊：选中项穿原版九宫格框+底金线，未选中项为轻暖浅底，按下微沉 1px。"""
        dy = 1.0 if pressed else 0.0
        if selected:
            self._draw_box_btn(x, y, w, h, selected=True, hover=hover, pressed=pressed, scale=1.5)
            txt = C.C_TEXT
        else:
            bg = (255, 224, 180) if hover else (246, 204, 160)
            edge = C.C_EDGE_GOLD if hover else C.C_EDGE_INNER
            C.fill_rect(x, y + dy, w, h, edge)
            C.fill_rect(x + 1, y + 1 + dy, w - 2, h - 2, bg)
            txt = C.C_TEXT if hover else C.C_EDGE_MID
        C.draw_fit(text, x + 5, y + (h - 16) / 2.0 + dy, w - 10, font_size, txt,
                   bold=selected, align="center", min_size=8.5)

    @objc.python_method
    def _draw_star_badge(self, x, y, size=14):
        if self.star2 is not None:
            C.draw(self.star2, x, y, size, size)
        else:
            C.fill_star(x + size / 2.0, y + size / 2.0, size * 0.48, (248, 200, 36))

    @objc.python_method
    def _add_hit(self, hit_id, kind, arg, rect, tip=""):
        self.hits.append((hit_id, kind, arg, rect, tip))

    # MARK: 绘制总入口

    def drawRect_(self, rect):
        if self.snap is None:
            return
        C.pixel_mode()
        b = self.bounds()
        C.draw_box9(self.textbox, 0, 0, b.size.width, b.size.height, scale=3)
        self.hits = []
        page = self.snap["page"]
        if page == "spots":
            self._draw_spots()
        elif page == "settings":
            self._draw_settings()
        else:
            self._draw_main()

    @objc.python_method
    def _draw_back_header(self, title, right_text=""):
        y = PAD
        bx, by, bw, bh = PAD, y, 72, 28
        hov = self.hover_id == "nav:back"
        self._draw_box_btn(bx, by, bw, bh, selected=False, hover=hov, scale=1.5)
        if self.arrow_l is not None:
            C.draw(self.arrow_l, bx + 8, by + 7, 13, 12)
        else:
            C.draw_text("◀", bx + 8, by + 5, 14, 16, C.text_attrs(11, C.C_TEXT))
        C.draw_text("返回", bx + 25, by + 5, 40, 18, C.text_attrs(11.5, C.C_TEXT, bold=True))
        self._add_hit("nav:back", "page", "main", (bx, by, bw, bh))

        C.draw_text(title, PAD + 74, y + 4, INNER_W - 148, 22,
                    C.text_attrs(14.0, C.C_TEXT, bold=True, align="center"))
        if right_text:
            C.draw_text(right_text, PAD + INNER_W - 76, y + 6, 76, 18,
                        C.text_attrs(11.0, C.C_EDGE_MID, align="right"))
        return y + 34

    # MARK: 主页 HUD（轻层级：展示区不套重框，可点按钮统一穿原版木框）

    @objc.python_method
    def _draw_main(self):
        s = self.snap
        y = self._draw_status_band(s, PAD)
        if self.season_open:
            y = self._draw_season_drawer(s, y + 6)
        _draw_divider(PAD, y + 5, INNER_W)
        y = self._draw_spot_row(s, y + 10)
        _draw_divider(PAD, y + 5, INNER_W)
        y = self._draw_action_section(s, y + 12)
        _draw_divider(PAD, y - 4, INNER_W)
        y = self._draw_tiles(s, y + 4)
        self._draw_footer(s, y)

    @objc.python_method
    def _draw_mini_badge(self, img, x, y, w=24, h=16):
        """给原版 12×8 时钟像素徽章加 1px 星露谷深木相框，与木框 HUD 浑然一体。"""
        C.fill_rect(x, y, w + 2, h + 2, C.C_EDGE_OUTER)
        C.draw(img, x + 1, y + 1, w, h)

    @objc.python_method
    def _draw_status_band(self, s, y):
        """顶部暖羊皮纸天气/季节天窗：原版时钟像素徽章 + 轻飘落花瓣/枫叶/雨丝/雪花 + 6 格金币槽。"""
        th = s["theme"]
        h = 80
        # 暖羊皮纸柔和内槽（彻底告别突兀冷蓝块，1px 柔木边 + 顶部 1px 淡高光）
        C.fill_rect(PAD, y, INNER_W, h, th["border"], 0.65)
        C.fill_rect(PAD + 1, y + 1, INNER_W - 2, h - 2, th["bg"])
        C.fill_rect(PAD + 1, y + 1, INNER_W - 2, 1, (255, 250, 236), 0.55)

        # 星露谷顶部像素飘落氛围（位于文字与金币槽后方，裁剪于槽内绝不溢出）
        _draw_ambient_weather(PAD, y, INNER_W, h, th["season"], th["weather"], self.ambient_t)

        # 左上：原版 12×8 时钟天气徽章 + 四季徽章（2× 清晰像素，带 1px 深木细框）
        w_img = self.weather_badges.get(th["weather"])
        s_img = self.season_badges.get(th["season"])
        if w_img is not None and s_img is not None:
            self._draw_mini_badge(w_img, PAD + 10, y + 8, 24, 16)
            self._draw_mini_badge(s_img, PAD + 39, y + 8, 24, 16)
            head_x = PAD + 70
        else:
            grid = _WEATHER_PIXELS.get(th["weather"], _WEATHER_PIXELS["sunny"])
            _draw_grid(grid, _WEATHER_PALETTE, PAD + 10, y + 8, step=2.0)
            sb_main, sb_dot = _SEASON_BADGE.get(th["season"], _SEASON_BADGE["spring"])
            C.fill_rect(PAD + 34, y + 11, 10, 10, C.C_EDGE_OUTER)
            C.fill_rect(PAD + 35, y + 12, 8, 8, sb_main)
            C.fill_rect(PAD + 37, y + 14, 4, 4, sb_dot)
            head_x = PAD + 48

        head = "%s · %s" % (th["season_zh"], th["weather_zh"])
        C.draw_text(head, head_x, y + 8, 120, 20, C.text_attrs(13.5, C.C_TEXT, bold=True))

        # 右上：原版九宫格换季小按钮
        sm = s["season_mode"]
        sbtn_lbl = "现实季节" if sm == "real" else ("%s · 自选" % th["season_zh"])
        sbtn_w = 82
        sbtn_x, sbtn_y, sbtn_h = PAD + INNER_W - sbtn_w - 8, y + 6, 24
        hov_se = self.hover_id == "act:season_toggle"
        self._draw_box_btn(sbtn_x, sbtn_y, sbtn_w, sbtn_h,
                           selected=(self.season_open or sm != "real"), hover=hov_se, scale=1.5)
        C.draw_fit(sbtn_lbl, sbtn_x + 5, sbtn_y + 4, sbtn_w - 10, 10.0, C.C_TEXT,
                   bold=(sm != "real" or self.season_open), align="center")
        self._add_hit("act:season_toggle", "toggle_season_bar", None, (sbtn_x, sbtn_y, sbtn_w, sbtn_h),
                      "点此切换季节（跟随现实或自由选择春夏秋冬，冬天也能买种子）")

        # 中行：星露谷风味小语（与左侧徽章对齐，干净利落）
        C.draw_fit(th["note"], PAD + 10, y + 31, INNER_W - 20, 10.5, th["accent"], align=None)

        # 底部：星露谷经典 6 格金币槽（支持平滑滚动数字与入账柔和暖金脉冲）
        gy = y + 50
        gx = PAD + 10
        _draw_grid(_G_COIN, _G_PALETTE, gx, gy + 1, step=2.0)
        shown_gold = int(round(self.display_gold)) if self.display_gold is not None else int(s["gold"])
        digits = str(min(999999, max(0, shown_gold))).rjust(6)
        slot_x0 = gx + 22
        cell_w, cell_h, cell_gap = 15, 20, 2
        glow = max(0.0, min(1.0, float(self.gold_glow)))
        for i, ch in enumerate(digits):
            cx = slot_x0 + i * (cell_w + cell_gap)
            C.fill_rect(cx, gy, cell_w, cell_h, C.C_EDGE_GOLD if glow > 0.1 else (166, 106, 68),
                        0.85 if glow > 0.1 else 0.7)
            C.fill_rect(cx + 1, gy + 1, cell_w - 2, cell_h - 2, (254, 236, 202))
            if glow > 0.01:
                C.fill_rect(cx + 1, gy + 1, cell_w - 2, cell_h - 2, (255, 224, 118), glow * 0.55)
            if ch != " ":
                _draw_pixel_digits(ch, cx + 3.5, gy + 4, 2.0, (124, 42, 18), shadow_rgb=None)

        if s["today_caught"] > 0:
            C.draw_text("今日 %d 条" % s["today_caught"], PAD + INNER_W - 88, gy + 2, 78, 18,
                        C.text_attrs(10.5, C.C_EDGE_MID, align="right"))
        return y + h

    @objc.python_method
    def _draw_season_drawer(self, s, y):
        """原地展开的 5 格季节选择条。"""
        h = 30
        gap = 5
        opts = HM.SEASON_MODES
        pw = (INNER_W - gap * (len(opts) - 1)) // len(opts)
        for i, (val, label) in enumerate(opts):
            px = PAD + i * (pw + gap)
            hid = "qseason:%s" % val
            sel = s["season_mode"] == val
            text = ("现实(%s)" % s["real_season_zh"]) if val == "real" else (label + "季")
            self._draw_pill(px, y, pw, h, text, selected=sel, hover=self.hover_id == hid, font_size=10.0)
            self._add_hit(hid, "set_season_quick", val, (px, y, pw, h),
                          "切换到%s" % ("跟随现实月份" if val == "real" else (label + "季（可买当季种子、钓当季鱼）")))
        return y + h

    @objc.python_method
    def _draw_spot_row(self, s, y):
        """轻层级钓点行：左展示当前钓点（无重框），右一枚清晰的原版「换钓点」九宫格按钮。"""
        h = 42
        hov = self.hover_id == "nav:spots"
        if hov:
            C.fill_rect(PAD, y + 1, INNER_W, h - 2, C.C_EDGE_INNER, 0.22)

        # 左：24×24 原版小水窗
        wx, wy = PAD + 4, y + 9
        C.fill_rect(wx, wy, 24, 24, C.C_EDGE_MID)
        if self.water is not None:
            C.draw_part(self.water, 0, 0, 32, 32, wx + 2, wy + 2, 20, 20)
        else:
            C.fill_rect(wx + 2, wy + 2, 20, 20, (64, 134, 198))
        C.fill_rect(wx + 2, wy + 2, 20, 2, (220, 244, 255), 0.75)

        C.draw_text("当前钓点", wx + 32, y + 4, 110, 15, C.text_attrs(9.5, C.C_EDGE_MID))
        C.draw_text(s["spot_name"], wx + 32, y + 19, 136, 20, C.text_attrs(13.0, C.C_TEXT, bold=True))

        # 右：原版九宫格「换钓点」按钮（一眼知道可点！）
        bw, bh = 80, 28
        bx, by = PAD + INNER_W - bw - 2, y + 7
        self._draw_box_btn(bx, by, bw, bh, selected=False, hover=hov, scale=1.5)
        C.draw_text("换钓点", bx + 10, by + 5, 48, 18, C.text_attrs(11.0, C.C_TEXT, bold=True))
        if self.arrow_r is not None:
            C.draw(self.arrow_r, bx + bw - 19, by + 8, 11, 10)
        else:
            C.draw_text("▸", bx + bw - 17, by + 5, 12, 16, C.text_attrs(11.0, C.C_TEXT))

        if s["spot_new"] > 0 or s["other_spot_new"] > 0:
            self._draw_star_badge(bx - 18, y + 14, 14)

        tip = ("点此切换钓点（当前有 %d 种新鱼，其他钓点有 %d 种新鱼）"
               % (s["spot_new"], s["other_spot_new"])
               if (s["spot_new"] or s["other_spot_new"]) else "点此查看并切换 6 个星露谷钓点")
        self._add_hit("nav:spots", "page", "spots", (PAD, y, INNER_W, h), tip)
        return y + h

    @objc.python_method
    def _draw_action_section(self, s, y):
        """中部核心节奏区：无多余外框，按钮统一使用原版九宫格木框（与商店按钮 100% 同源）。"""
        if s["phase"] == pomodoro.IDLE:
            gap = 10
            bw = (INNER_W - gap) // 2
            bh = 58
            # 左：开始专注（主按钮，选中暖金强调）
            lx = PAD
            hov_l = self.hover_id == "act:focus"
            self._draw_box_btn(lx, y, bw, bh, selected=True, hover=hov_l, scale=2.0)
            self._draw_idle_btn_icon("tomato", lx + 14, y + 17, 24)
            C.draw_text("开始专注", lx + 44, y + 10, bw - 50, 20, C.text_attrs(13.0, C.C_TEXT, bold=True))
            C.draw_text("%d 分钟" % s["durations"][0], lx + 44, y + 31, bw - 50, 16,
                        C.text_attrs(10.5, C.C_EDGE_MID))
            self._add_hit("act:focus", "menu", ("start_focus", None), (lx, y, bw, bh),
                          "专注 %d 分钟后自动升起鱼塘" % s["durations"][0])

            # 右：抛竿摸鱼（次按钮）
            rx = PAD + bw + gap
            hov_r = self.hover_id == "act:fish"
            self._draw_box_btn(rx, y, bw, bh, selected=False, hover=hov_r, scale=2.0)
            self._draw_idle_btn_icon("bobber", rx + 14, y + 17, 24, bobber_pref=s["bobber_pref"])
            C.draw_text("抛竿摸鱼", rx + 44, y + 10, bw - 50, 20, C.text_attrs(13.0, C.C_TEXT, bold=True))
            C.draw_text("%d 分钟" % s["durations"][1], rx + 44, y + 31, bw - 50, 16,
                        C.text_attrs(10.5, C.C_EDGE_MID))
            self._add_hit("act:fish", "menu", ("fish_now", None), (rx, y, bw, bh),
                          "不开番茄钟，直接垂钓 %d 分钟" % s["durations"][1])
            return y + bh + 12

        # 进行中（专注 / 摸鱼）：直接呼吸在羊皮纸上，清爽无框套框
        is_focus = s["phase"] == pomodoro.FOCUS
        clock_rgb = C.C_EDGE_MID if s["paused"] else C.C_TEXT
        step = 3.0
        cw = _pixel_digits_width(s["clock"], step)
        _draw_pixel_digits(s["clock"], PAD + (INNER_W - cw) / 2.0, y + 2, step, clock_rgb,
                           shadow_rgb=(232, 180, 128))

        C.draw_fit(s["phase_sub"], PAD + 8, y + 27, INNER_W - 16, 11.0, C.C_EDGE_MID, align="center")

        # 星露谷经验条风格进度槽（平滑推进不硬跳）
        px, py, pw, ph = PAD + 6, y + 48, INNER_W - 12, 10
        C.fill_rect(px, py, pw, ph, C.C_EDGE_MID)
        C.fill_rect(px + 1, py + 1, pw - 2, ph - 2, (226, 174, 128))
        prog = self.display_progress if self.display_progress is not None else s["progress"]
        fill_w = max(0, int(round((pw - 2) * max(0.0, min(1.0, prog)))))
        bar_rgb = (188, 134, 62) if s["paused"] else ((214, 82, 52) if is_focus else (62, 142, 198))
        if fill_w > 0:
            C.fill_rect(px + 1, py + 1, fill_w, ph - 2, bar_rgb)

        # 双原版九宫格按钮（高度 34 与商店按钮完全一致，文字舒展居中不压边）
        gap = 10
        bw = (INNER_W - gap) // 2
        by, bh = y + 66, 34
        lx, rx = PAD, PAD + bw + gap
        pause_lbl = "继续" if s["paused"] else "暂停"
        self._draw_box_btn(lx, by, bw, bh, selected=False, hover=self.hover_id == "act:pause", scale=1.5)
        C.draw_fit(pause_lbl, lx + 10, by + 8, bw - 20, 12.0, C.C_TEXT, bold=False, align="center")
        self._add_hit("act:pause", "menu", ("pause_resume", None), (lx, by, bw, bh),
                      "暂停或继续当前计时")

        if is_focus:
            right_lbl, right_act = "提前收工，去钓鱼", "skip_to_break"
            right_tip = "结束本轮专注，直接打开鱼塘"
        elif s["free_fishing"]:
            right_lbl, right_act = "结束摸鱼", "stop_timer"
            right_tip = "收起鱼塘，回到空闲"
        else:
            right_lbl, right_act = "收工，开始专注", "start_focus"
            right_tip = "收起鱼塘，进入下一轮专注"
        self._draw_box_btn(rx, by, bw, bh, selected=True, hover=self.hover_id == "act:next", scale=1.5)
        C.draw_fit(right_lbl, rx + 10, by + 8, bw - 20, 12.0, C.C_TEXT, bold=True, align="center")
        self._add_hit("act:next", "menu", (right_act, None), (rx, by, bw, bh), right_tip)

        # 低存在感次级文字链
        ly = by + bh + 4
        if is_focus:
            fx, fw = PAD + INNER_W - 76, 76
            hov_f = self.hover_id == "act:stop"
            C.draw_text("放弃本轮", fx, ly + 1, fw, 16,
                        C.text_attrs(10.5, (176, 48, 32) if hov_f else C.C_EDGE_MID, align="right"))
            self._add_hit("act:stop", "menu", ("stop_timer", None), (fx, ly, fw, 18),
                          "停止当前番茄钟，不计入农田生长")
        else:
            if s["boss_visible"] or s["boss_hidden"]:
                blbl = "唤回水面" if s["boss_hidden"] else "藏起水面"
                hov_b = self.hover_id == "act:boss"
                C.draw_text(blbl, PAD + 2, ly + 1, 100, 16,
                            C.text_attrs(10.5, C.C_TEXT if hov_b else C.C_EDGE_MID))
                self._add_hit("act:boss", "menu", ("boss_toggle", None), (PAD, ly, 100, 18),
                              "老板键快捷键 %s：立刻隐藏或恢复鱼塘" % s["boss_key_label"])
            if not s["free_fishing"]:
                fx, fw = PAD + INNER_W - 76, 76
                hov_f = self.hover_id == "act:stop"
                C.draw_text("结束摸鱼", fx, ly + 1, fw, 16,
                            C.text_attrs(10.5, (176, 48, 32) if hov_f else C.C_EDGE_MID, align="right"))
                self._add_hit("act:stop", "menu", ("stop_timer", None), (fx, ly, fw, 18),
                              "结束休息并停止番茄钟")
        return ly + 22

    @objc.python_method
    def _draw_idle_btn_icon(self, kind, x, y, size, bobber_pref=0):
        img = None
        if kind == "tomato":
            img = self.tomato
        elif kind == "bobber":
            idx = 0 if bobber_pref == "random" else int(bobber_pref or 0)
            img = C.image(ui_path("bobber_icon_%d" % idx)) or C.image(ui_path("bobber_icon_0"))
        if img is not None:
            C.draw(img, x, y, size, size)
        else:
            C.fill_oval(x + 4, y + 4, size - 8, size - 8,
                        (218, 64, 46) if kind == "tomato" else (64, 138, 198))

    @objc.python_method
    def _draw_tiles(self, s, y):
        """下部三格入口：统一穿原版九宫格小木框（与图鉴浮漂选中框 100% 一致）。"""
        tiles = s["tiles"]
        n = max(1, len(tiles))
        gap = 8
        tw = (INNER_W - gap * (n - 1)) // n
        th = 76
        for i, t in enumerate(tiles):
            tx = PAD + i * (tw + gap)
            hid = "tile:" + t["id"]
            hov = self.hover_id == hid
            self._draw_box_btn(tx, y, tw, th, selected=False, hover=hov, scale=2.0)
            if hov:
                C.fill_rect(tx + 12, y + th - 8, tw - 24, 2, C.C_EDGE_GOLD)
            icon = self._tile_icon(t)
            ix, iy = tx + (tw - 24) / 2.0, y + 8
            if icon is not None:
                C.draw(icon, ix, iy, 24, 24)
            else:
                C.fill_rect(ix + 4, iy + 4, 16, 16, C.C_EDGE_GOLD)
            C.draw_fit(t["title"], tx + 8, y + 34, tw - 16, 11.5, C.C_TEXT, bold=True, align="center")
            C.draw_fit(t["sub"], tx + 8, y + 50, tw - 16, 9.5,
                       (154, 78, 6) if t["badge"] else C.C_EDGE_MID, bold=t["badge"], align="center")
            if t["badge"]:
                self._draw_star_badge(tx + tw - 19, y + 7, 13)
            self._add_hit(hid, "menu", (t["action"], None), (tx, y, tw, th), t["detail"])

        ty = y + th + 4
        if self.hover_tip:
            C.draw_fit(self.hover_tip, PAD + 2, ty, INNER_W - 4, 10.0, C.C_EDGE_MID, align="center")
        return ty + 16

    @objc.python_method
    def _tile_icon(self, t):
        kind, iid = t["icon_kind"], t["icon_id"]
        if kind == "fish":
            return C.image(fish_icon_path(iid))
        if kind == "crop" and iid:
            return C.image(junk_icon_path(iid)) or C.image(ui_path("dirt"))
        if kind == "dirt":
            return C.image(ui_path("dirt"))
        if kind == "rod":
            return C.image(ui_path("rod_" + (iid or "bamboo"))) or C.image(ui_path("rod_bamboo"))
        return None

    @objc.python_method
    def _draw_footer(self, s, y):
        _draw_divider(PAD, y, INNER_W)
        fy = y + 6
        hov_s = self.hover_id == "nav:settings"
        C.draw_text("偏好设置", PAD + 2, fy + 2, 86, 18,
                    C.text_attrs(11.5, C.C_TEXT if hov_s else C.C_EDGE_MID, bold=hov_s))
        self._add_hit("nav:settings", "page", "settings", (PAD, fy, 86, 22),
                      "季节、时长、水面、图标与老板键设置")

        hov_q = self.hover_id == "act:quit"
        C.draw_text("退出", PAD + INNER_W - 56, fy + 2, 54, 18,
                    C.text_attrs(11.5, (176, 48, 32) if hov_q else C.C_EDGE_MID, bold=hov_q, align="right"))
        self._add_hit("act:quit", "menu", ("quit", None), (PAD + INNER_W - 56, fy, 56, 22), "退出 DeskPond")

    # MARK: 子页 · 切换钓点

    @objc.python_method
    def _draw_spots(self):
        s = self.snap
        th = s["theme"]
        y = self._draw_back_header("选择钓点", "%s · %s" % (th["season_zh"], th["weather_zh"]))
        for row in s["spots"]:
            rh = 34
            if row["unlocked"]:
                hid = "spot:" + row["key"]
                hov = self.hover_id == hid
                sel = row["selected"]
                if sel:
                    self._draw_box_btn(PAD, y, INNER_W, rh, selected=True, hover=hov, scale=1.5)
                else:
                    if hov:
                        C.fill_rect(PAD, y, INNER_W, rh, C.C_EDGE_INNER, 0.25)
                    _draw_divider(PAD + 6, y + rh - 1, INNER_W - 12)
                if sel:
                    C.fill_rect(PAD + 12, y + 13, 8, 8, C.C_EDGE_GOLD)
                    C.fill_rect(PAD + 14, y + 15, 4, 4, (255, 244, 196))
                else:
                    C.fill_rect(PAD + 13, y + 14, 6, 6, C.C_EDGE_INNER)
                C.draw_text(row["name"], PAD + 28, y + 8, 136, 18,
                            C.text_attrs(12.5, C.C_TEXT, bold=sel))
                if row["new_count"] > 0:
                    self._draw_star_badge(PAD + INNER_W - 84, y + 10, 14)
                    C.draw_text("%d 种新鱼" % row["new_count"], PAD + INNER_W - 68, y + 9, 60, 16,
                                C.text_attrs(10.5, (158, 78, 6), bold=True, align="right"))
                self._add_hit(hid, "spot", row["key"], (PAD, y, INNER_W, rh))
            else:
                C.draw_text(row["name"], PAD + 14, y + 8, 110, 18, C.text_attrs(12.0, (156, 112, 88)))
                C.draw_text("再收录 %d 种鱼解锁" % row["need"], PAD + 120, y + 9, INNER_W - 132, 16,
                            C.text_attrs(10.0, (156, 112, 88), align="right"))
                _draw_divider(PAD + 6, y + rh - 1, INNER_W - 12)
            y += rh + 6

        if s["bobber_total"] and s["bobber_count"] > 1:
            y += 4
            hid = "nav:bobbers"
            hov = self.hover_id == hid
            self._draw_box_btn(PAD, y, INNER_W, 34, selected=False, hover=hov, scale=2.0)
            self._draw_idle_btn_icon("bobber", PAD + 12, y + 7, 20, bobber_pref=s["bobber_pref"])
            C.draw_text("更换浮漂样式", PAD + 38, y + 8, 126, 18, C.text_attrs(12.0, C.C_TEXT, bold=True))
            C.draw_text("%d/%d" % (s["bobber_count"], s["bobber_total"]),
                        PAD + INNER_W - 76, y + 9, 50, 16, C.text_attrs(10.5, C.C_EDGE_MID, align="right"))
            if self.arrow_r is not None:
                C.draw(self.arrow_r, PAD + INNER_W - 22, y + 12, 11, 10)
            self._add_hit(hid, "menu", ("show_bobbers", None), (PAD, y, INNER_W, 34))

    # MARK: 子页 · 偏好设置

    @objc.python_method
    def _draw_settings(self):
        s = self.snap
        y = self._draw_back_header("偏好设置")

        # 5B：顶部 2 格轻切换（「常用」/「界面与快捷」）
        tab_gap = 6
        tab_w = (INNER_W - tab_gap) // 2
        for idx, (tkey, tlbl) in enumerate([("general", "常用设置"), ("display", "界面与快捷")]):
            tx = PAD + idx * (tab_w + tab_gap)
            hid = "stab:" + tkey
            sel = self.settings_tab == tkey
            self._draw_pill(tx, y, tab_w, 26, tlbl, selected=sel,
                            hover=self.hover_id == hid, pressed=self.pressed_id == hid, font_size=11.0)
            self._add_hit(hid, "settings_tab", tkey, (tx, y, tab_w, 26))
        y += 34

        def seg_row(label, opts, current, action_kind, key_prefix):
            nonlocal y
            lw = 68
            C.draw_text(label, PAD + 2, y + 6, lw, 16, C.text_attrs(11.0, C.C_TEXT, bold=True))
            gx = PAD + lw
            gw = INNER_W - lw
            gap = 4
            pw = (gw - gap * (len(opts) - 1)) // len(opts)
            for i, (val, text) in enumerate(opts):
                px = gx + i * (pw + gap)
                hid = "%s:%d" % (key_prefix, i)
                sel = (current == val) if not isinstance(val, float) else abs(current - val) < 0.05
                self._draw_pill(px, y + 1, pw, 26, text, selected=sel, hover=self.hover_id == hid,
                                pressed=self.pressed_id == hid, font_size=10.5)
                self._add_hit(hid, action_kind, val, (px, y + 1, pw, 26))
            y += 34

        gap = 8
        half_w = (INNER_W - gap) // 2

        if self.settings_tab == "display":
            seg_row("水面宽度", [("full", "通栏"), ("half", "半屏"), ("corner", "角落")],
                    s["pond_width"], "set_width", "pw")
            seg_row("水面高度", [(70.0, "低"), (110.0, "中"), (180.0, "高")],
                    float(s["pond_height"]), "set_height", "ph")
            seg_row("水透明度", [(1.0, "100%"), (0.8, "80%"), (0.6, "60%")],
                    float(s["pond_alpha"]), "set_alpha", "pa")
            seg_row("顶栏图标", [(False, "原版彩色"), (True, "极简单色")],
                    s["mono_icon"], "set_mono", "mono")

            y += 6
            toggles = [
                ("tog:desk", "桌面农田 · %s" % ("开" if s["farm_desktop"] else "关"),
                 s["farm_desktop"], "toggle_farm_desktop", None),
                ("tog:level", "农田 · %s" % ("浮在上方" if s["farm_top"] else "压在桌面"),
                 s["farm_top"], "set_farm_top", not s["farm_top"]),
            ]
            for idx, (hid, txt, on, act, arg) in enumerate(toggles):
                rx = PAD + idx * (half_w + gap)
                self._draw_pill(rx, y, half_w, 26, txt, selected=on, hover=self.hover_id == hid,
                                pressed=self.pressed_id == hid, font_size=10.5)
                self._add_hit(hid, "stay_menu", (act, arg), (rx, y, half_w, 26))
            y += 34

            _draw_divider(PAD, y, INNER_W)
            y += 10
            boss_lbl = "老板键 · 已启用" if s["boss_trusted"] is True else "老板键 · 去授权"
            bw1 = INNER_W - 94 - gap
            self._draw_box_btn(PAD, y, bw1, 28, selected=s["boss_trusted"] is True,
                               hover=self.hover_id == "act:boss_auth",
                               pressed=self.pressed_id == "act:boss_auth", scale=1.5)
            C.draw_fit(boss_lbl, PAD + 6, y + 6, bw1 - 12, 10.5, C.C_TEXT,
                       bold=s["boss_trusted"] is True, align="center")
            self._add_hit("act:boss_auth", "menu", ("enable_boss_key", None), (PAD, y, bw1, 28))

            rx2 = PAD + bw1 + gap
            self._draw_box_btn(rx2, y, 94, 28, selected=False,
                               hover=self.hover_id == "act:rebuild",
                               pressed=self.pressed_id == "act:rebuild", scale=1.5)
            C.draw_fit("重载素材", rx2 + 6, y + 6, 82, 10.5, C.C_TEXT, bold=False, align="center")
            self._add_hit("act:rebuild", "menu", ("rebuild_assets", None), (rx2, y, 94, 28))
            return

        # 常用设置
        seg_row("季节模式", HM.SEASON_MODES, s["season_mode"], "set_season", "se")

        cur_dur = s["durations"]
        custom_dur = cur_dur not in MM.DURATIONS
        dur_opts = [((f, b), "%d+%d" % (f, b)) for f, b in MM.DURATIONS]
        dur_opts.append(("custom", "%d+%d" % cur_dur if custom_dur else "自定义"))
        seg_row("番茄时长", dur_opts, "custom" if custom_dur else cur_dur, "set_dur", "dur")

        seg_row("钓鱼手感", [("original", "原版"), ("casual", "轻松")], s["mode"], "set_mode", "mode")
        seg_row("结算方式", [(False, "出货箱"), (True, "自动卖出")],
                s["auto_sell"], "set_auto_sell", "sell")
        seg_row("收获方式", [(False, "手动收获"), (True, "自动收获")],
                s["auto_harvest"], "set_auto_harvest", "harv")

        y += 6
        toggles = [
            ("tog:farm", "种田 · %s" % ("开" if s["farm_on"] else "关"), s["farm_on"], "toggle_farm", None),
            ("tog:sound", "音效 · %s" % ("开" if s["sound_on"] else "关"), s["sound_on"], "toggle_sound", None),
        ]
        for idx, (hid, txt, on, act, arg) in enumerate(toggles):
            rx = PAD + idx * (half_w + gap)
            self._draw_pill(rx, y, half_w, 26, txt, selected=on, hover=self.hover_id == hid,
                            pressed=self.pressed_id == hid, font_size=10.5)
            self._add_hit(hid, "stay_menu", (act, arg), (rx, y, half_w, 26))


class HudPopover(object):
    """菜单栏星露谷木框 HUD 弹出控制器（统一克制动效：轻浮现、平滑高度伸缩、金币滚动）。"""

    def __init__(self, app):
        self.app = app
        self.window = None
        self.view = None
        self.page = "main"
        self.season_open = False
        self.settings_tab = "general"
        self._monitors = []
        self._alpha = M.Tween(1.0)
        self._slide = M.Tween(0.0)
        self._height_tw = M.Tween(0.0)
        self._gold_tw = M.Tween(0.0)
        self._gold_pulse = M.Pulse(0.28)
        self._prog_tw = M.Tween(0.0)
        self._anchor_x = 0.0
        self._anchor_top = 0.0
        self._gold_inited = False
        self._ambient_t0 = 0.0
        self._last_ambient = 0.0

    @property
    def visible(self):
        return self.window is not None and self.window.isVisible()

    def toggle(self, anchor_btn=None, at_mouse=False):
        if self.visible:
            self.hide()
        else:
            self.show(anchor_btn=anchor_btn, at_mouse=at_mouse)

    def show(self, anchor_btn=None, at_mouse=False, page="main"):
        self.page = page
        self.season_open = False
        now = time.monotonic()
        self._ambient_t0 = now
        self._last_ambient = now
        snap = HM.build_snapshot(self.app, page=self.page, now=now)
        h = page_height(snap, season_open=self.season_open, settings_tab=self.settings_tab)
        x, y = self._place(h, anchor_btn=anchor_btn, at_mouse=at_mouse)
        self._anchor_x = x
        self._anchor_top = y + h
        self._height_tw.snap(h)
        self._alpha.snap(0.0)
        self._alpha.to(1.0, now, M.DUR_FAST)
        self._slide.snap(6.0)
        self._slide.to(0.0, now, M.DUR_FAST)
        if not self._gold_inited:
            self._gold_tw.snap(snap["gold"])
            self._gold_inited = True
        else:
            prev_g = self._gold_tw.target
            if snap["gold"] != prev_g:
                if snap["gold"] > prev_g:
                    self._gold_pulse.fire(now)
                self._gold_tw.to(snap["gold"], now, M.DUR_NUM)
        self._prog_tw.snap(snap["progress"])

        rect = NSMakeRect(x, round(y + self._slide.value(now)), W, h)
        if self.window is None:
            self.window = C.overlay_window(rect, click_through=False)
            try:
                self.window.setHasShadow_(True)
                self.window.setLevel_(POPUP_LEVEL)
            except Exception:
                pass
            self.view = HudView.alloc().initWithFrame_(NSMakeRect(0, 0, W, h))
            self.view.on_action = self._handle
            self.window.setContentView_(self.view)
        else:
            self.window.setFrame_display_(rect, True)
            self.view.setFrame_(NSMakeRect(0, 0, W, h))
        self.view.season_open = self.season_open
        self.view.settings_tab = self.settings_tab
        self.view.snap = snap
        self.view.display_gold = self._gold_tw.value(now)
        self.view.gold_glow = self._gold_pulse.level(now)
        self.view.display_progress = self._prog_tw.value(now)
        self.view.hover_id = None
        self.view.pressed_id = None
        self.view.hover_tip = ""
        self.view.setNeedsDisplay_(True)
        try:
            self.window.setAlphaValue_(self._alpha.value(now))
        except Exception:
            pass
        self.window.makeKeyAndOrderFront_(None)
        try:
            self.window.makeFirstResponder_(self.view)
        except Exception:
            pass
        self._install_dismiss()

    def hide(self):
        self._remove_dismiss()
        self.season_open = False
        if self.window is not None:
            self.window.orderOut_(None)

    def refresh(self, now=None):
        """开着时同步倒计时/状态，或操作后立即重绘并平滑过渡高度与金币数值。"""
        if not self.visible or self.view is None:
            return
        now = time.monotonic() if now is None else now
        snap = HM.build_snapshot(self.app, page=self.page, now=now)
        h = page_height(snap, season_open=self.season_open, settings_tab=self.settings_tab)
        if abs(self._height_tw.target - h) > 0.5:
            self._height_tw.to(h, now, M.DUR_FAST)
        if abs(self._gold_tw.target - snap["gold"]) >= 1.0:
            if snap["gold"] > self._gold_tw.target:
                self._gold_pulse.fire(now)
            self._gold_tw.to(snap["gold"], now, M.DUR_NUM)
        if abs(self._prog_tw.target - snap["progress"]) > 0.002:
            self._prog_tw.to(snap["progress"], now, M.DUR_NUM)

        cur_h = round(self._height_tw.value(now))
        old_f = self.window.frame()
        if abs(old_f.size.height - cur_h) >= 1.0:
            rect = NSMakeRect(self._anchor_x, round(self._anchor_top - cur_h + self._slide.value(now)), W, cur_h)
            self.window.setFrame_display_(rect, True)
            self.view.setFrame_(NSMakeRect(0, 0, W, cur_h))
        self.view.season_open = self.season_open
        self.view.settings_tab = self.settings_tab
        self.view.snap = snap
        self.view.display_gold = self._gold_tw.value(now)
        self.view.gold_glow = self._gold_pulse.level(now)
        self.view.display_progress = self._prog_tw.value(now)
        self.view.setNeedsDisplay_(True)

    def update(self, now):
        """主循环每帧轻驱动：仅在有活跃动效或主页天气飘落时刷新，隐藏/减少动态效果时 0 CPU。"""
        if not self.visible or self.view is None:
            return
        win_anim = self._alpha.active(now) or self._slide.active(now) or self._height_tw.active(now)
        view_anim = self._gold_tw.active(now) or self._gold_pulse.active(now) or self._prog_tw.active(now)
        ambient_tick = (
            self.page == "main"
            and not M.reduce_motion()
            and (now - self._last_ambient) >= 0.05
        )
        if not (win_anim or view_anim or ambient_tick):
            return
        if win_anim:
            try:
                self.window.setAlphaValue_(self._alpha.value(now))
            except Exception:
                pass
            cur_h = round(self._height_tw.value(now))
            ny = round(self._anchor_top - cur_h + self._slide.value(now))
            f = self.window.frame()
            if abs(f.size.height - cur_h) >= 0.5 or abs(f.origin.y - ny) >= 0.5:
                self.window.setFrame_display_(NSMakeRect(self._anchor_x, ny, W, cur_h), True)
                self.view.setFrame_(NSMakeRect(0, 0, W, cur_h))
        if view_anim:
            self.view.display_gold = self._gold_tw.value(now)
            self.view.gold_glow = self._gold_pulse.level(now)
            self.view.display_progress = self._prog_tw.value(now)
        if ambient_tick:
            self._last_ambient = now
            self.view.ambient_t = 2.4 + (now - self._ambient_t0)
        if view_anim or ambient_tick:
            self.view.setNeedsDisplay_(True)

    def _place(self, h, anchor_btn=None, at_mouse=False):
        vf = NSScreen.mainScreen().visibleFrame()
        sx, sy, sw, sh = vf.origin.x, vf.origin.y, vf.size.width, vf.size.height
        x = sx + sw - W - 12
        y = sy + sh - h - 4
        if at_mouse:
            m = NSEvent.mouseLocation()
            x = m.x - W / 2.0
            y = m.y - h - 6
        elif anchor_btn is not None:
            try:
                bf = anchor_btn.window().frame()
                x = bf.origin.x + bf.size.width / 2.0 - W / 2.0
                y = bf.origin.y - h - 4
            except Exception:
                pass
        x = max(sx + 8, min(sx + sw - W - 8, x))
        y = max(sy + 8, min(sy + sh - h - 2, y))
        return round(x), round(y)

    def _install_dismiss(self):
        self._remove_dismiss()

        def check_outside(ev):
            if not self.visible:
                return
            loc = NSEvent.mouseLocation()
            f = self.window.frame()
            if f.origin.x <= loc.x <= f.origin.x + f.size.width and f.origin.y <= loc.y <= f.origin.y + f.size.height:
                return
            try:
                bf = self.app.status_item.button().window().frame()
                if bf.origin.x <= loc.x <= bf.origin.x + bf.size.width and bf.origin.y <= loc.y <= bf.origin.y + bf.size.height:
                    return
            except Exception:
                pass
            self.hide()

        def on_global(ev):
            check_outside(ev)

        def on_local(ev):
            check_outside(ev)
            return ev

        for m in (NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(MOUSE_DOWN_MASK, on_global),
                  NSEvent.addLocalMonitorForEventsMatchingMask_handler_(MOUSE_DOWN_MASK, on_local)):
            if m is not None:
                self._monitors.append(m)

    def _remove_dismiss(self):
        for m in self._monitors:
            try:
                NSEvent.removeMonitor_(m)
            except Exception:
                pass
        self._monitors = []

    def _handle(self, kind, arg):
        if kind == "esc":
            if self.season_open:
                self.season_open = False
                self.refresh()
            elif self.page != "main":
                self.page = "main"
                self.refresh()
            else:
                self.hide()
            return
        if kind == "toggle_season_bar":
            self.season_open = not self.season_open
            self.refresh()
            return
        if kind == "set_season_quick":
            self.app.menu_do("set_season_mode", arg)
            self.season_open = False
            self.refresh()
            return
        if kind == "set_season":
            self.app.menu_do("set_season_mode", arg)
            self.refresh()
            return
        if kind == "settings_tab":
            self.settings_tab = arg
            self.refresh()
            return
        if kind == "page":
            self.season_open = False
            self.page = arg
            self.refresh()
            return
        if kind == "spot":
            self.app.menu_do("set_spot", arg)
            self.page = "main"
            self.refresh()
            return
        if kind == "set_dur":
            if arg == "custom":
                self.hide()
                self.app.menu_do("custom_durations", True)
            else:
                self.app.menu_do("set_durations", arg)
                self.refresh()
            return
        if kind == "set_mode":
            self.app.menu_do("set_mode", arg)
            self.refresh()
            return
        if kind == "set_width":
            self.app.menu_do("set_pond_width", arg)
            self.refresh()
            return
        if kind == "set_height":
            self.app.menu_do("set_pond_height", arg)
            self.refresh()
            return
        if kind == "set_alpha":
            self.app.menu_do("set_pond_alpha", arg)
            self.refresh()
            return
        if kind == "set_mono":
            self.app.menu_do("set_menu_icon_mono", bool(arg))
            self.refresh()
            return
        if kind == "set_auto_sell":
            self.app.menu_do("set_auto_sell", bool(arg))
            self.refresh()
            return
        if kind == "set_auto_harvest":
            self.app.menu_do("set_auto_harvest", bool(arg))
            self.refresh()
            return
        if kind == "stay_menu":
            act, val = arg
            self.app.menu_do(act, val)
            self.refresh()
            return
        if kind == "menu":
            act, val = arg
            self.hide()
            self.app.menu_do(act, val)
