# -*- coding: utf-8 -*-
"""钓鱼竖条（小游戏界面）和钓完的结果提示。"""
import math
import time

import objc
from Cocoa import NSMakeRect, NSView

from .. import progression
from ..gamecontent import fish_icon_path, junk_icon_path, ui_path
from . import common as C
from . import layout as L
from . import motion as M

TRACK_BLUE = (150, 190, 240)
BAR_GREEN = (120, 220, 40)
FISH_FALLBACK = (240, 150, 60)
PERFECT_HEAD = 32   # 竖条上方留给「PERFECT!」悬浮金标的透明空间


class PanelView(NSView):
    """竖条框 + 绿条 + 小鱼 + 右侧进度 + 完美起竿「PERFECT!」金标。"""

    def initWithFrame_(self, frame):
        self = objc.super(PanelView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.game = None
        self.scale = 3
        self.now = 0.0
        self.perfect_since = None       # 完美起竿时刻：竖条顶部浮起金色 PERFECT! 徽标
        self.panel = C.image(ui_path("panel"))
        self.bar_top = C.image(ui_path("bar_top"))
        self.bar_mid = C.image(ui_path("bar_mid"))
        self.bar_bot = C.image(ui_path("bar_bot"))
        self.fish = C.image(ui_path("fish"))
        self.chest = C.image(ui_path("chest"))
        self.star2 = C.image(ui_path("star_2"))
        return self

    def isFlipped(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    def mouseDown_(self, event):
        pass        # 按住与否由 NSEvent.pressedMouseButtons() 统一判断

    def drawRect_(self, rect):
        g = self.game
        s = self.scale
        oy = PERFECT_HEAD
        C.pixel_mode()
        if self.panel is not None:
            C.draw(self.panel, 0, oy, L.PANEL_W * s, L.PANEL_H * s)
        else:
            C.stardew_box(NSMakeRect(8 * s, oy, 30 * s, L.PANEL_H * s), step=s)
            C.fill_rect(L.TRACK_X * s, oy + 3 * s, L.TRACK_W * s, 139 * s, TRACK_BLUE)
        if g is None:
            return
        t = self.now
        # 绿条
        x, y, w, h = L.bar_rect(g, s)
        alpha = L.bar_alpha(g.fish_in_bar(), t)
        if self.bar_mid is not None:
            cap = 2 * s
            C.draw(self.bar_top, x, oy + y, w, cap, alpha)
            C.draw(self.bar_mid, x, oy + y + cap, w, h - cap * 2, alpha)
            C.draw(self.bar_bot, x, oy + y + h - cap, w, cap, alpha)
        else:
            C.fill_rect(x, oy + y, w, h, BAR_GREEN, alpha)
        # 小鱼：在绿条里时轻轻抖
        shake = math.sin(t * 40) * 0.5 if g.fish_in_bar() else 0.0
        fx, fy, fw, fh = L.fish_rect(g, s, shake)
        if self.fish is not None:
            C.draw(self.fish, fx, oy + fy, fw, fh)
        else:
            C.fill_oval(fx, oy + fy, fw, fh, FISH_FALLBACK)
        # 宝箱：罩住一会儿就拿到，下面一条小进度
        if g.treasure_visible:
            cx, cy, cw, ch = L.treasure_rect(g, s)
            if self.chest is not None:
                C.draw(self.chest, cx, oy + cy, cw, ch)
            else:
                C.fill_rect(cx, oy + cy + ch * 0.35, cw, ch * 0.65, (150, 90, 40))
                C.fill_rect(cx, oy + cy, cw, ch * 0.4, (190, 120, 50))
                C.fill_rect(cx + cw * 0.4, oy + cy + ch * 0.3, cw * 0.2, ch * 0.2, (250, 210, 60))
            px, py, pw, ph = L.treasure_progress_rect(g, s)
            if pw > 0:
                C.fill_rect(px, oy + py, pw, ph, (250, 200, 60))
        # 右侧进度：红 → 绿
        px, py, pw, ph = L.progress_rect(g.progress, s)
        if ph > 0:
            C.fill_rect(px, oy + py, pw, ph, L.progress_color(g.progress))
        # 完美一竿高光：全程未漏鱼起竿时，顶部轻浮起金色像素「PERFECT!」徽标
        if self.perfect_since is not None:
            self._draw_perfect_badge(t - self.perfect_since)

    @objc.python_method
    def _draw_perfect_badge(self, elapsed):
        pw = L.PANEL_W * self.scale
        k = 1.0 if M.reduce_motion() else M.ease_out(min(1.0, max(0.0, elapsed) / 0.16))
        by = round(6 + (1.0 - k) * 8)
        bw, bh = min(pw, 108), 22
        bx = round((pw - bw) / 2.0)
        C.fill_rect(bx, by, bw, bh, C.C_EDGE_OUTER, k)
        C.fill_rect(bx + 1, by + 1, bw - 2, bh - 2, C.C_EDGE_GOLD, k)
        C.fill_rect(bx + 2, by + 2, bw - 4, bh - 4, (255, 242, 186), k)
        if self.star2 is not None:
            C.draw(self.star2, bx + 5, by + 4, 14, 14, k)
        C.draw_text("PERFECT!", bx + 18, by + 3, bw - 22, 16,
                    C.text_attrs(11.5, (158, 66, 8), bold=True, align="center"))


class PanelWindow(object):

    def __init__(self):
        self.window = None
        self.view = None
        self.hide_at = None

    def finish(self, now, hold, perfect=False):
        """小游戏结束：进度条停在最后的样子再留 hold 秒（完美一竿时顶部亮起 PERFECT!），然后收起。"""
        if self.view is not None:
            self.view.perfect_since = now if perfect else None
            self.view.now = now
            self.view.setNeedsDisplay_(True)
        if hold <= 0:
            self.hide()
        else:
            self.hide_at = now + hold

    def show(self, game, cast_x, screen_frame, water_top_y, scale):
        self.hide_at = None
        w, h = L.PANEL_W * scale, L.PANEL_H * scale + PERFECT_HEAD
        x = screen_frame.origin.x + L.panel_origin(cast_x, screen_frame.size.width, scale)
        y = water_top_y + 18
        rect = NSMakeRect(x, y, w, h)
        if self.window is None:
            self.window = C.overlay_window(rect, click_through=False)
            self.view = PanelView.alloc().initWithFrame_(NSMakeRect(0, 0, w, h))
            self.window.setContentView_(self.view)
        else:
            self.window.setFrame_display_(rect, False)
            self.view.setFrame_(NSMakeRect(0, 0, w, h))
        self.view.scale = scale
        self.view.game = game
        self.view.perfect_since = None
        self.window.orderFrontRegardless()

    def hide(self):
        self.hide_at = None
        if self.window is not None:
            self.window.orderOut_(None)
            self.view.game = None
            self.view.perfect_since = None

    def update(self, now):
        if self.hide_at is not None and now >= self.hide_at:
            self.hide()
        if self.window is not None and self.window.isVisible():
            self.view.now = now
            self.view.setNeedsDisplay_(True)


# MARK: 结果提示（0 系统 Emoji + 动态高度防叠字 + 统一轻淡入）

TOAST_W = 336
TOAST_H = 132
TOAST_H_TREASURE = 154


class ToastView(NSView):

    def initWithFrame_(self, frame):
        self = objc.super(ToastView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.result = None
        self.message = None
        self.items = {}         # 物品 id -> Junk（宝箱内容的中文名）
        self.textbox = C.image(ui_path("textbox"))
        self.star2 = C.image(ui_path("star_2"))
        self.star3 = C.image(ui_path("star_3"))
        self.chest = C.image(ui_path("chest"))
        return self

    def isFlipped(self):
        return True

    def drawRect_(self, rect):
        C.pixel_mode()
        b = self.bounds()
        w, h = b.size.width, b.size.height
        C.draw_box9(self.textbox, 0, 0, w, h, scale=3)
        r = self.result
        if r is None:
            if self.message:
                C.draw_text(self.message, 22, 20, w - 44, h - 30,
                            C.text_attrs(15, C.C_TEXT, bold=True))
            return
        if r.junk:
            C.draw(C.image(junk_icon_path(r.fish.id)), 20, 22, 64, 64)
            C.draw_text(r.fish.display_name, 100, 22, w - 118, 24, C.text_attrs(18, C.C_TEXT, bold=True))
            C.draw_text("钓上来一个杂物……", 100, 50, w - 118, 20, C.text_attrs(12.5, C.C_TEXT))
            xp = "+%d 经验" % r.xp + (" · 钓鱼升至 %d 级！" % r.level_up if r.level_up else "")
            C.draw_fit(xp, 100, 72, w - 118, 11.5, (56, 122, 42) if r.level_up else C.C_EDGE_MID,
                       bold=bool(r.level_up), align=None)
            C.draw_text("点水面再来一竿", 100, 94, w - 118, 18, C.text_attrs(11.5, C.C_EDGE_MID))
            return
        if not r.caught:
            icon = C.image(fish_icon_path(r.fish.id, shadow=True))
            C.draw(icon, 20, 22, 64, 64)
            C.draw_text("鱼跑掉了……", 100, 28, w - 118, 24, C.text_attrs(17, C.C_TEXT, bold=True))
            C.draw_text("点水面再来一竿", 100, 58, w - 118, 20, C.text_attrs(12.5, C.C_TEXT))
            return

        # 钓到鱼：原版像素鱼图 + 品质星 + 清晰分层无 Emoji 无叠字
        C.draw(C.image(fish_icon_path(r.fish.id)), 20, 20, 64, 64)
        if r.quality:
            star = C.image(ui_path("star_%d" % r.quality))
            if star is not None:
                C.draw(star, 14, 62, 24, 24)
            else:
                C.fill_star(26, 74, 9, progression.QUALITY_COLORS[r.quality])

        C.draw_fit(r.fish.display_name, 100, 15, w - 120, 18.0, C.C_TEXT, bold=True, align=None)
        line = "%d 英寸（约 %d 厘米）" % (r.size, round(r.size * 2.54))
        if r.quality:
            line += " · %s" % progression.QUALITY_NAMES[r.quality]
        C.draw_fit(line, 100, 42, w - 118, 12.0, C.C_TEXT, align=None)

        # 原版像素星标徽章行（取代 ✨ / 🏆 Emoji）
        tx = 100
        if r.is_new:
            if self.star2 is not None:
                C.draw(self.star2, tx, 64, 13, 13)
                tx += 16
            C.draw_text("新鱼种", tx, 62, 48, 18, C.text_attrs(12.0, (166, 82, 8), bold=True))
            tx += 52
        if r.is_record:
            badge_star = self.star3 or self.star2
            if badge_star is not None:
                C.draw(badge_star, tx, 64, 13, 13)
                tx += 16
            C.draw_text("破纪录", tx, 62, 48, 18, C.text_attrs(12.0, (132, 56, 148), bold=True))
            tx += 52
        if r.perfect:
            C.draw_text("完美!", tx, 62, 46, 18, C.text_attrs(12.0, C.C_EDGE_GOLD, bold=True))

        # 经验 + 金币/出货箱 + 升级（单行自适应字号，绝不换行压底）
        if getattr(r, "shipped", False):
            xp = "+%d 经验 · 入出货箱（%dg）" % (r.xp, r.gold)
        else:
            xp = "+%d 经验 · +%dg" % (r.xp, r.gold)
        if r.level_up:
            xp += " · 升至 %d 级!" % r.level_up
        C.draw_fit(xp, 100, 84, w - 116, 11.5,
                   (56, 122, 42) if r.level_up else C.C_EDGE_MID,
                   bold=bool(r.level_up), align=None, min_size=9.5)

        # 宝箱收获独立底栏（原版钓鱼宝箱像素图，彻底告别 🎁 和叠字）
        if r.treasure:
            C.fill_rect(18, 107, w - 36, 1, C.C_EDGE_INNER)
            bx = 20
            if self.chest is not None:
                C.draw(self.chest, bx, 114, 18, 20)
                bx += 24
            names = "、".join("%s ×%d" % (self._item_name(i), n) for i, n in r.treasure)
            C.draw_fit("宝箱：" + names, bx, 116, w - bx - 18, 11.5, C.C_TEXT, bold=True, align=None)

    @objc.python_method
    def _item_name(self, item_id):
        it = self.items.get(item_id)
        return it.display_name if it is not None else item_id


class Toast(object):

    def __init__(self, items=None):
        self.window = None
        self.view = None
        self.items = items or {}
        self._alpha = M.Tween(1.0)
        self._slide = M.Tween(0.0)
        self._base_x = 0.0
        self._base_y = 0.0
        self._cur_h = TOAST_H

    def _show(self, cast_x, screen_frame, water_top_y, h=TOAST_H):
        now = time.monotonic()
        self._cur_h = h
        x = screen_frame.origin.x + cast_x * screen_frame.size.width - TOAST_W / 2.0
        x = max(screen_frame.origin.x + 12,
                min(screen_frame.origin.x + screen_frame.size.width - TOAST_W - 12, x))
        y = water_top_y + 24
        self._base_x, self._base_y = x, y
        self._alpha.snap(0.0)
        self._alpha.to(1.0, now, M.DUR_FAST)
        self._slide.snap(-5.0)
        self._slide.to(0.0, now, M.DUR_FAST)
        rect = NSMakeRect(x, y + self._slide.value(now), TOAST_W, h)
        if self.window is None:
            self.window = C.overlay_window(rect, click_through=True)
            self.view = ToastView.alloc().initWithFrame_(NSMakeRect(0, 0, TOAST_W, h))
            self.view.items = self.items
            self.window.setContentView_(self.view)
        else:
            self.window.setFrame_display_(rect, False)
            self.view.setFrame_(NSMakeRect(0, 0, TOAST_W, h))
        try:
            self.window.setAlphaValue_(self._alpha.value(now))
        except Exception:
            pass
        self.window.orderFrontRegardless()
        self.view.setNeedsDisplay_(True)

    def show_result(self, result, cast_x, screen_frame, water_top_y):
        h = TOAST_H_TREASURE if getattr(result, "treasure", None) else TOAST_H
        self._show(cast_x, screen_frame, water_top_y, h=h)
        self.view.result = result
        self.view.message = None

    def show_message(self, text, screen_frame, water_top_y):
        self._show(0.5, screen_frame, water_top_y, h=TOAST_H)
        self.view.result = None
        self.view.message = text

    def update(self, now):
        if self.window is None or not self.window.isVisible():
            return
        if not (self._alpha.active(now) or self._slide.active(now)):
            return
        try:
            self.window.setAlphaValue_(self._alpha.value(now))
        except Exception:
            pass
        self.window.setFrame_display_(
            NSMakeRect(self._base_x, round(self._base_y + self._slide.value(now)), TOAST_W, self._cur_h),
            False,
        )

    def hide(self):
        if self.window is not None and self.window.isVisible():
            self.window.orderOut_(None)
