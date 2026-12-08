# -*- coding: utf-8 -*-
"""Windows 版农田：完成番茄时的小卡片、「我的农田」窗口（支持手动收获与选种子详情）、桌面农田摆件（单击收获/双击打开/0.8s 洒水）。"""
import math

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import QWidget

from .. import farm as farmlib
from .. import fishdata
from .. import gear as gearlib
from ..gamecontent import crop_sprite_path, fish_icon_path, junk_icon_path
from ..ui.farm_window_model import (CAPTION_H, CARD_PITCH, CARD_W, CHOOSER_H, DESK_COLS, DESK_PAD_X,
                                    DESK_TILE, DESK_W, GAP, ICON, PAD, PLAN_H, PLOT, POP_SECONDS, S,
                                    SOIL_Y, WIN_PITCH, WIN_W, caption_y, card_h, chooser_items,
                                    desk_h, desk_plot_xy, desk_tiles, lines_y, plan_label,
                                    plot_rect, win_h)
from . import platform as P
from . import qtdraw as C
from .base import GameWindow

CARD_SECONDS = 5.0
SPLASH_SECONDS = 0.8
DESK_H = desk_h(1)


def _seed_detail(seed, name_of):
    if seed is None:
        return "自动选择：优先种当季种子，空地自动补种"
    meta = farmlib.CROPS.get(seed)
    if not meta:
        return name_of(seed)
    harvest_id = meta[1]
    season = farmlib.SEED_SEASON.get(seed, "spring")
    days = farmlib.days_to_grow(seed)
    s_zh = fishdata.SEASON_ZH.get(season, season)
    sell = gearlib.crop_price(harvest_id)
    return "%s · %s季 · %d 个番茄成熟 · 卖 %dg" % (name_of(seed), s_zh, days, sell)


def paint_farm(view, closable):
    """卡片和「我的农田」窗口共用的画法：地 + 作物 + 手动收获按钮 + 计划与选种子。"""
    W, H = view.width(), view.height()
    tb = C.ui("textbox")
    C.draw_box9(tb, 0, 0, W, H, scale=4)
    view.hits = []
    if closable:
        view.close_rect = C.draw_close(W - C.CLOSE_SIZE - 12, 12)
    if view.title:
        tx = PAD
        if getattr(view, "title_tomato", False):
            tom = C.ui("tomato")
            if tom is not None:
                C.draw(tom, tx, 23, 18, 18)
                tx += 23
        C.draw_text(view.title, tx, 24, W - tx - PAD - (28 if closable else 0), 22,
                    C.text_attrs(13.5, C.C_TEXT, bold=True))
    if view.farm is None:
        return

    star2 = C.ui("star_2")
    collection = getattr(view, "collection", None)
    mature_cnt = sum(1 for i in range(view.farm.size) if (view.farm.info(i) or {}).get("mature"))
    if collection is not None and mature_cnt > 0 and getattr(view, "on_harvest", None) is not None:
        bw, bh = 104, 28
        bx = W - (C.CLOSE_SIZE + 22 if closable else PAD) - bw
        by = 17
        C.draw_box9(tb, bx, by, bw, bh, scale=1.5, fallback_step=2)
        C.fill_rect(bx + 4, by + 4, bw - 8, bh - 8, (255, 240, 190), 0.5)
        C.fill_rect(bx + 8, by + bh - 6, bw - 16, 2, C.C_EDGE_GOLD)
        if star2 is not None:
            C.draw(star2, bx + 8, by + 7, 13, 13)
        C.draw_fit("全部收获", bx + 22, by + 6, bw - 28, 11.0, C.C_TEXT, bold=True, align="center")
        view.hits.append((("harvest_all", None), (bx, by, bw, bh)))

    dirt = C.ui("dirt")
    harvested = dict(view.report.harvested) if view.report else {}
    pitch = getattr(view, "pitch", CARD_PITCH)
    for i in range(view.farm.size):
        x, y, w, h = plot_rect(i, getattr(view, "ox", 0), pitch)
        if dirt is not None:
            C.draw(dirt, x, y, w, h)
        else:
            C.fill_rect(x, y + 6, w, h - 6, (96, 58, 30))
            C.fill_rect(x + 3, y + 9, w - 6, h - 12, (122, 76, 40))
        info = view.farm.info(i)
        label = "空地"
        is_mature = False
        if info is not None:
            img = C.image(crop_sprite_path(info["seed"]))
            cx, cy = x, y + PLOT - 10 - 32 * S
            if img is not None:
                C.draw_part(img, info["frame"] * 16, 0, 16, 32, cx, cy, 16 * S, 32 * S)
            else:
                hh = 8 + info["frame"] * 9
                C.fill_rect(cx + 8 * S - 2, cy + 32 * S - hh, 4, hh, (70, 160, 60))
            if info["mature"]:
                is_mature = True
                label = "%s · 可收" % view.name_of(info["harvest"])
                if star2 is not None:
                    C.draw(star2, x + w - 14, y - 22, 16, 16)
                else:
                    C.fill_star(x + w - 6, y - 14, 6, (248, 200, 36))
            else:
                label = "%s %d/%d" % (view.name_of(info["harvest"]), info["days"], info["total"])
        if i in harvested:
            C.draw(C.image(junk_icon_path(harvested[i])), x + 8, y - 38, 28, 28)
            C.draw_text("+1", x + 34, y - 34, 30, 16, C.text_attrs(12, (40, 120, 30), True))
            if info is None:
                label = "收获了"
        C.draw_fit(label, x - GAP / 2.0 + 2, y + h + 6, w + GAP - 4, 10.5,
                   (164, 82, 8) if is_mature else C.C_TEXT, bold=is_mature)
    ty = lines_y(view.farm.rows, pitch)
    if collection is not None:
        _paint_plans(view, collection)
        ty += PLAN_H
    small = C.text_attrs(11.5, C.C_TEXT)
    for line in view.lines:
        lh = C.text_height(line, small, W - PAD * 2)
        C.draw_text(line, PAD, ty, W - PAD * 2, lh + 4, small)
        ty += lh + 2
    flash_text = getattr(view, "flash_text", "")
    if flash_text and collection is not None:
        C.draw_fit(flash_text, PAD, ty, W - PAD * 2, 11.0, (48, 122, 36), bold=True, align=None)
    if collection is not None:
        _paint_chooser(view, collection, W, H - CHOOSER_H)


def _paint_plans(view, collection):
    for i in range(view.farm.size):
        x, y, w, h = plot_rect(i, getattr(view, "ox", 0), getattr(view, "pitch", CARD_PITCH))
        bx, by, bw, bh = x - GAP / 2.0 + 2, y + h + 22, w + GAP - 4, 22
        on = view.choosing == i
        if on:
            C.fill_rect(bx + 8, by + bh - 2, bw - 16, 2, C.C_EDGE_GOLD)
        C.draw_fit(plan_label(collection, i, view.name_of), bx - 8, by + 3, bw + 16, 10.5,
                   C.C_EDGE_GOLD if on else C.C_EDGE_MID, bold=on)
        view.hits.append((("plot", i), (x - 6, y - 60, w + 12, h + 60 + PLAN_H + 16)))


def _paint_chooser(view, collection, width, top):
    tb = C.ui("textbox")
    C.fill_rect(PAD, top, width - PAD * 2, 1, C.C_EDGE_INNER)
    if view.choosing is None:
        C.draw_text("点一块地，选它下次种什么（不选就自动，当季优先）", PAD, top + 12, width - PAD * 2, 36,
                    C.text_attrs(11.5, C.C_EDGE_MID))
        return
    C.draw_text("第 %d 块地下次种：" % (view.choosing + 1), PAD, top + 10, width - PAD * 2, 18,
                C.text_attrs(12, C.C_TEXT, bold=True))
    cur = collection.farm_plan[view.choosing]
    hover_seed = getattr(view, "hover_seed", "__none__")
    per_row = max(1, int((width - PAD * 2 + 8) // (ICON + 8)))
    for k, seed in enumerate(chooser_items(collection)):
        x = PAD + (k % per_row) * (ICON + 8)
        y = top + 34 + (k // per_row) * (ICON + 8)
        hov = (hover_seed != "__none__" and hover_seed == seed)
        if seed == cur:
            C.draw_box9(tb, x - 3, y - 3, ICON + 6, ICON + 6, scale=2, fallback_step=2)
        elif hov:
            C.fill_rect(x - 2, y - 2, ICON + 4, ICON + 4, (255, 240, 190), 0.55)
            C.fill_rect(x - 2, y + ICON, ICON + 4, 2, C.C_EDGE_GOLD)
        if seed is None:
            C.draw_text("自动", x, y + 10, ICON, 16, C.text_attrs(11, C.C_TEXT, bold=True, align="center"))
        else:
            C.draw(C.image(junk_icon_path(seed)), x + 2, y + 2, ICON - 4, ICON - 4)
            n = str(collection.count(seed))
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                C.draw_text(n, x + ICON - 16 + dx, y + ICON - 14 + dy, 16, 14,
                            C.text_attrs(10, (60, 30, 20), bold=True, align="right"))
            C.draw_text(n, x + ICON - 16, y + ICON - 14, 16, 14,
                        C.text_attrs(10, (255, 255, 255), bold=True, align="right"))
        view.hits.append((("seed", seed), (x, y, ICON, ICON)))
    shown_seed = hover_seed if hover_seed != "__none__" else cur
    tip_y = top + CHOOSER_H - 38
    C.fill_rect(PAD, tip_y, width - PAD * 2, 24, (252, 234, 194))
    C.draw_fit(_seed_detail(shown_seed, view.name_of), PAD + 8, tip_y + 4, width - PAD * 2 - 16,
               10.5, (148, 72, 18), bold=hover_seed != "__none__", align=None)


class FarmCardWidget(QWidget):

    def __init__(self):
        super(FarmCardWidget, self).__init__()
        P.make_overlay(self, click_through=True)
        self.resize(WIN_W, card_h(1))
        self.ox = (WIN_W - CARD_W) / 2.0
        self.farm, self.report, self.title, self.lines = None, None, "", []
        self.title_tomato = True
        self.name_of = str
        self.close_rect = None
        self.hits = []

    def paintEvent(self, e):
        with C.painting(self):
            paint_farm(self, closable=False)


class FarmCard(object):
    """有收获 / 播种 / 送种子时，右上角弹出来几秒的小卡片。不抢焦点、点击穿透。"""

    def __init__(self, name_of):
        self.name_of = name_of
        self.view = None
        self.until = 0.0

    @property
    def window(self):
        return self.view

    def show(self, farm, report, now, round_no=None):
        if self.view is None:
            self.view = FarmCardWidget()
        g = QGuiApplication.primaryScreen().availableGeometry()
        self.view.move(g.x() + g.width() - WIN_W - 16, g.y() + 8)
        self.view.resize(WIN_W, card_h(farm.rows))
        v = self.view
        v.farm, v.report, v.name_of = farm, report, self.name_of
        v.title_tomato = True
        v.title = "完成%s个番茄 · 农田过了一天" % ("第 %d " % round_no if round_no else "一")
        v.lines = farmlib.describe(report, self.name_of)
        v.show()
        v.update()
        self.until = now + CARD_SECONDS

    def update(self, now):
        if self.visible and now >= self.until:
            self.view.hide()

    @property
    def visible(self):
        return self.view is not None and self.view.isVisible()


class FarmWindowWidget(GameWindow):

    def __init__(self):
        super(FarmWindowWidget, self).__init__(WIN_W, win_h(1), "我的农田")
        self.ox = (WIN_W - CARD_W) / 2.0
        self.pitch = WIN_PITCH
        self.farm, self.report, self.title, self.lines = None, None, "我的农田", []
        self.title_tomato = False
        self.name_of = str
        self.collection = None
        self.choosing = None
        self.hover_seed = "__none__"
        self.on_pick = None
        self.on_harvest = None
        self.flash_text = ""
        self.hits = []

    def mouseMoveEvent(self, e):
        if self.collection is None or self.choosing is None:
            return
        px, py = e.position().x(), e.position().y()
        hs = "__none__"
        for (kind, key), r in self.hits:
            if kind == "seed" and r[0] <= px <= r[0] + r[2] and r[1] <= py <= r[1] + r[3]:
                hs = key
                break
        if hs != self.hover_seed:
            self.hover_seed = hs
            self.update()

    def leaveEvent(self, e):
        if self.hover_seed != "__none__":
            self.hover_seed = "__none__"
            self.update()

    def on_click(self, x, y):
        for (kind, key), r in self.hits:
            if r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]:
                if kind == "harvest_all":
                    if self.on_harvest:
                        self.on_harvest(None)
                elif kind == "plot":
                    info = self.farm.info(key) if self.farm is not None else None
                    if info is not None and info["mature"] and self.on_harvest:
                        self.on_harvest(key)
                    else:
                        self.choosing = None if self.choosing == key else key
                        self.hover_seed = "__none__"
                elif kind == "seed" and self.choosing is not None:
                    if self.on_pick:
                        self.on_pick(self.choosing, key)
                    self.choosing = None
                    self.hover_seed = "__none__"
                self.update()
                return True
        return False

    def paintEvent(self, e):
        with C.painting(self):
            paint_farm(self, closable=True)


class FarmWindow(object):
    """托盘菜单 →「我的农田…」。"""

    def __init__(self, farm, collection, name_of, season=None, on_change=None, on_harvest=None):
        self.farm, self.collection, self.name_of = farm, collection, name_of
        self.season, self.on_change, self.on_harvest = season, on_change, on_harvest
        self.view = None

    @property
    def window(self):
        return self.view

    def refresh(self):
        if self.view is None:
            return
        v = self.view
        if v.height() != win_h(self.farm.rows):
            v.setFixedSize(WIN_W, win_h(self.farm.rows))
        v.farm, v.name_of = self.farm, self.name_of
        n = sum(self.collection.count(s) for s in farmlib.CROPS)
        mature = sum(1 for i in range(self.farm.size) if (self.farm.info(i) or {}).get("mature"))
        if mature > 0:
            v.lines = ["有 %d 块地已成熟，点作物即可收获 · 手上 %d 包种子" % (mature, n)]
        else:
            v.lines = ["每完成一个番茄长一天 · 手上 %d 包种子" % n]
        v.update()

    def harvest(self, plot=None):
        if self.on_harvest is not None:
            rep = self.on_harvest(plot)
        else:
            season = self.season() if self.season else "spring"
            rep = (farmlib.harvest_all(self.farm, self.collection, season)
                   if plot is None else farmlib.harvest_plot(self.farm, self.collection, plot, season))
            if self.on_change:
                self.on_change()
        if rep is not None and rep.harvested and self.view is not None:
            lines = farmlib.describe(rep, self.name_of)
            self.view.flash_text = lines[0] if lines else ""
        self.refresh()

    def pick(self, plot, seed):
        farmlib.set_plan(self.farm, self.collection, plot, seed, self.season() if self.season else "spring")
        self.refresh()
        if self.on_change:
            self.on_change()

    def show(self):
        if self.view is None:
            self.view = FarmWindowWidget()
            self.view.collection = self.collection
            self.view.on_pick = self.pick
            self.view.on_harvest = self.harvest
            self.view.center()
        self.refresh()
        self.view.present()


# MARK: 桌面摆件（没有底、没有框，只有原版物件；支持单击收获、双击打开、0.8s 洒水）

class FarmDeskWidget(QWidget):

    def __init__(self, on_top=True):
        super(FarmDeskWidget, self).__init__()
        self.on_top = None
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.set_level(on_top)
        self.resize(DESK_W, DESK_H)
        self.farm = None
        self.caption = ""
        self.watered = False
        self.now = 0.0
        self.pops = []
        self.splash_since = None
        self.on_moved = None
        self.on_menu = None
        self.on_open_farm = None
        self.on_harvest = None
        self._drag = None
        self._press_global = None
        self._press_local = None
        self._dragged = False

    def set_level(self, on_top):
        on_top = bool(on_top)
        if on_top == self.on_top:
            return
        self.on_top = on_top
        shown = self.isVisible()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
                            | Qt.NoDropShadowWindowHint
                            | (Qt.WindowStaysOnTopHint if on_top else Qt.WindowStaysOnBottomHint))
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        P.set_no_activate(self)
        if shown:
            self.show()

    def _hit_mature_plot(self, px, py):
        if self.farm is None:
            return None
        t = DESK_TILE
        for i in range(self.farm.size - 1, -1, -1):
            info = self.farm.info(i)
            if info is None or not info["mature"]:
                continue
            x, sy = desk_plot_xy(i)
            if x - 2 <= px <= x + t + 2 and sy - t * 0.75 <= py <= sy + t:
                return i
        return None

    def enterEvent(self, e):
        self.setCursor(Qt.OpenHandCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press_global = QCursor.pos()
            self._press_local = (e.position().x(), e.position().y())
            self._drag = self._press_global - self.pos()
            self._dragged = False
            self.setCursor(Qt.ClosedHandCursor)
        elif e.button() == Qt.RightButton and self.on_menu is not None:
            self.on_menu().exec(QCursor.pos())

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            cur = QCursor.pos()
            if not self._dragged and self._press_global is not None:
                d = cur - self._press_global
                if abs(d.x()) + abs(d.y()) >= 4:
                    self._dragged = True
            if self._dragged:
                self.move(cur - self._drag)

    def mouseReleaseEvent(self, e):
        self.setCursor(Qt.OpenHandCursor)
        if self._drag is not None:
            was_dragged = self._dragged
            local = self._press_local
            self._drag = None
            self._press_global = None
            self._press_local = None
            self._dragged = False
            if was_dragged:
                if self.on_moved:
                    self.on_moved()
            elif local is not None and self.on_harvest is not None:
                hit = self._hit_mature_plot(local[0], local[1])
                if hit is not None:
                    self.on_harvest(hit)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.on_open_farm is not None:
            hit = self._hit_mature_plot(e.position().x(), e.position().y())
            if hit is None:
                self.on_open_farm()

    def paintEvent(self, e):
        t, ox = DESK_TILE, DESK_PAD_X
        star2 = C.ui("star_2")
        with C.painting(self):
            fence = [C.ui(k) for k in ("fence_l", "fence_m", "fence_r")]
            for c in range(DESK_COLS):
                piece = fence[0 if c == 0 else (2 if c == DESK_COLS - 1 else 1)]
                if piece is not None:
                    C.draw(piece, ox + c * t, SOIL_Y - int(t * 1.7), t, t * 2)
                else:
                    C.fill_rect(ox + c * t + t * 0.4, SOIL_Y - t * 1.2, t * 0.2, t * 1.1, (120, 70, 40))
                    C.fill_rect(ox + c * t, SOIL_Y - t * 0.9, t, t * 0.15, (150, 95, 50))
            rows = self.farm.rows if self.farm is not None else 1
            for i, (dry, wet) in enumerate(desk_tiles(rows)):
                x, y = desk_plot_xy(i)
                img = C.ui(dry)
                if img is not None:
                    C.draw(img, x, y, t, t)
                    if self.watered:
                        C.draw(C.ui(wet), x, y, t, t)
                else:
                    C.fill_rect(x + 2, y + 4, t - 4, t - 8, (96, 60, 34) if self.watered else (122, 76, 40))
            if self.farm is not None:
                for i in range(self.farm.size):
                    info = self.farm.info(i)
                    if info is None:
                        continue
                    img = C.image(crop_sprite_path(info["seed"]))
                    x, sy = desk_plot_xy(i)
                    if img is not None:
                        C.draw_part(img, info["frame"] * 16, 0, 16, 32, x, sy - t - 6, t, 2 * t)
                    else:
                        hh = 8 + info["frame"] * 9
                        C.fill_rect(x + t / 2.0 - 2, sy + t - 6 - hh, 4, hh, (70, 160, 60))
                    if info["mature"]:
                        if star2 is not None:
                            C.draw(star2, x + t - 14, sy - 20, 14, 14)
                        else:
                            C.fill_star(x + t - 7, sy - 13, 6, (248, 200, 36))
            # 开始专注 0.8s 自动洒水微水花
            if self.splash_since is not None:
                sk = (self.now - self.splash_since) / SPLASH_SECONDS
                if 0.0 <= sk <= 1.0:
                    a = (1.0 - sk) * 0.92
                    spread = 1.0 - (1.0 - sk) ** 3
                    arc_y = math.sin(sk * math.pi) * 16.0
                    n_plots = self.farm.size if self.farm is not None else DESK_COLS
                    for i in range(n_plots):
                        x, sy = desk_plot_xy(i)
                        cx, cy = x + t * 0.5, sy + t * 0.45
                        for d_i in range(6):
                            ang = (d_i / 6.0) * math.pi * 2.0 + 0.3
                            dx = math.cos(ang) * (4.0 + 18.0 * spread)
                            dy = math.sin(ang) * (2.0 + 6.0 * spread) - arc_y
                            px, py = round(cx + dx), round(cy + dy)
                            C.fill_rect(px, py, 3, 3, (118, 192, 246), a)
                            C.fill_rect(px, py, 2, 2, (230, 248, 255), a)
            for plot, item, start in self.pops:
                k = (self.now - start) / POP_SECONDS
                if 0 <= k <= 1:
                    x, sy = desk_plot_xy(plot)
                    C.draw(C.image(junk_icon_path(item)), x + t * 0.15, sy - 12 - k * 40,
                           t * 0.7, t * 0.7, 1.0 - k * k)
            if self.caption:
                self._draw_caption(caption_y(rows))

    def _draw_caption(self, cy):
        raw = self.caption or ""
        icon = None
        if raw.startswith("🍅"):
            icon = C.ui("tomato")
        elif raw.startswith("🐟"):
            icon = C.image(fish_icon_path("145")) or C.ui("bobber_icon_0")
        clean = raw
        for ch in ("🍅", "🐟", "⏸"):
            clean = clean.replace(ch, "")
        clean = " ".join(clean.split())
        pad, size = 14, 12.0
        icon_gap = 18 if icon is not None else 0
        avail = DESK_W - 4 - pad * 2 - icon_gap
        while size > 9 and C.text_size(clean, C.text_attrs(size, C.C_TEXT, True)).width > avail:
            size -= 0.5
        attrs = C.text_attrs(size, C.C_TEXT, True)
        ts = C.text_size(clean, attrs)
        tw = min(ts.width, avail)
        bw, bh = tw + pad * 2 + icon_gap, CAPTION_H
        bx = (DESK_W - bw) / 2.0
        C.draw_box9(C.ui("textbox"), bx, cy, bw, bh, scale=2)
        cx = bx + pad
        if icon is not None:
            C.draw(icon, cx, cy + (bh - 14) / 2.0, 14, 14)
        C.draw_text(clean, cx + icon_gap, cy + (bh - ts.height) / 2.0, tw + 4, ts.height + 2, attrs)


class FarmDesk(object):
    """番茄钟期间的农田摆件（可选）：浮在所有窗口上面（默认），或压在桌面上。拖动可以换位置。"""

    def __init__(self, farm, name_of, load_pos=None, save_pos=None):
        self.farm = farm
        self.name_of = name_of
        self.load_pos = load_pos or (lambda: None)
        self.save_pos = save_pos or (lambda pos: None)
        self.view = None
        self.on_top = True
        self.on_menu = None
        self.on_open_farm = None
        self.on_harvest = None

    def contains(self, pos):
        return self.visible and self.view.frameGeometry().contains(pos)

    @property
    def window(self):
        return self.view

    def set_on_top(self, on_top):
        self.on_top = bool(on_top)
        if self.view is not None:
            self.view.set_level(self.on_top)

    def _create(self):
        self.view = FarmDeskWidget(self.on_top)
        self.view.on_menu = self.on_menu
        self.view.on_open_farm = self.on_open_farm
        self.view.on_harvest = self.on_harvest
        g = QGuiApplication.primaryScreen().availableGeometry()
        pos = self.load_pos()
        if pos:
            self.view.move(int(pos[0]), int(pos[1]))
        else:
            self.view.move(g.x() + g.width() - DESK_W - 60, g.y() + 200)
        self.view.on_moved = lambda: self.save_pos([self.view.x(), self.view.y()])

    def refresh(self, season=None, caption=None, watered=None):
        if self.view is None:
            return
        h = desk_h(self.farm.rows)
        if self.view.height() != h:
            self.view.resize(DESK_W, h)
        self.view.farm = self.farm
        if watered is not None:
            self.view.watered = bool(watered)
        if caption is not None and caption != self.view.caption:
            self.view.caption = caption
        self.view.update()

    def pop(self, harvested, now):
        if self.view is not None and harvested:
            self.view.pops = list(self.view.pops) + [(i, item, now) for i, item in harvested]
            self.view.now = now
            self.view.update()

    def splash(self, now):
        """开始专注时触发 0.8s 自动洒水微水花。"""
        if self.view is not None and self.visible:
            self.view.splash_since = now
            self.view.now = now
            self.view.update()

    def update(self, now):
        v = self.view
        if v is None or not self.visible:
            return
        dirty = False
        if v.pops:
            v.now = now
            v.pops = [(p, it, st) for (p, it, st) in v.pops if now - st <= POP_SECONDS]
            dirty = True
        if v.splash_since is not None:
            v.now = now
            if now - v.splash_since > SPLASH_SECONDS:
                v.splash_since = None
            dirty = True
        if dirty:
            v.update()

    def set_visible(self, show):
        if show:
            if self.view is None:
                self._create()
                self.refresh()
            if not self.view.isVisible():
                self.view.show()
        elif self.visible:
            self.view.hide()

    @property
    def visible(self):
        return self.view is not None and self.view.isVisible()
