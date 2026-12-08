# -*- coding: utf-8 -*-
"""屏幕底部的水面：升起/退下动画、浮漂、咬钩的「！」、状态提示。

水面高度可以拖动顶边调整（双击顶边恢复默认），宽度和透明度在菜单里选。
点水面的横向位置决定浮漂落点，纵向位置决定水深：越靠下水越深。
"""
import math

import objc
from Cocoa import NSEvent, NSMakeRect, NSMenu, NSScreen, NSView

from .. import session as S
from .. import world
from ..gamecontent import bobber_styles, fish_icon_path, ui_path
from . import common as C
from . import layout as L
from . import motion as M

WATER_BASE = (60, 110, 200)         # 没有水面贴图时的底色
FOAM = (230, 245, 255)

# 星露谷各钓点原版水色滤镜 (RGB, alpha)
_SPOT_TINT = {
    "river":  None,
    "lake":   ((16, 76, 124), 0.15),
    "ocean":  ((10, 44, 116), 0.24),
    "forest": ((22, 102, 82), 0.20),
    "woods":  ((18, 122, 74), 0.34),
    "desert": ((24, 134, 118), 0.28),
}


def _strip_emoji(text):
    for ch in ("🐟", "🍅", "⏸", "🎣", "🏆", "🔓"):
        text = text.replace(ch, "")
    return " ".join(text.split())


class PondView(NSView):

    def initWithFrame_(self, frame):
        self = objc.super(PondView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.session = None
        self.now = 0.0
        self.status_line = ""
        self.hint = ""
        self.hint_until = 0.0
        self.on_click = None
        self.on_menu = None         # 右键：返回一个 NSMenu
        self.on_resize = None       # on_resize(高度, 是否松手)
        self.pond_h = L.POND_HEIGHT
        self.hover_handle = False
        self.dragging = False
        self.drag_y0 = 0.0
        self.drag_h0 = L.POND_HEIGHT
        self.water = C.image(ui_path("water"))
        self.exclaim = C.image(ui_path("exclaim"))
        self.textbox = C.image(ui_path("textbox"))
        self.fish_badge = C.image(fish_icon_path("145")) or C.image(ui_path("bobber_icon_0"))
        self.spot = world.DEFAULT_SPOT
        self.season = "spring"
        self.weather = "sunny"
        self.bobber_styles = bobber_styles()   # 缓存里有几种原版浮漂（0 = 用代码画）
        return self

    def isFlipped(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    def mouseDown_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        b = self.bounds()
        w = b.size.width
        sess = self.session
        top = L.POND_HEADROOM + L.water_top(sess.level if sess else 1.0, self.pond_h)
        if _can_resize(sess) and self.on_resize and L.near_handle(p.y, top):
            if event.clickCount() == 2:
                self.on_resize(L.POND_HEIGHT, True)
                return
            # 用屏幕坐标算拖动距离：拖的时候窗口自己在变高，视图坐标会跟着跑
            self.dragging = True
            self.drag_y0 = NSEvent.mouseLocation().y
            self.drag_h0 = self.pond_h
            return
        if self.on_click:
            rel = L.depth_rel(p.y, top, b.size.height)
            self.on_click(p.x / w if w else 0.5, world.depth_from_rel(rel), rel)

    def rightMouseDown_(self, event):
        if self.on_menu is not None and (self.session is None or self.session.state != S.PLAYING):
            m = self.on_menu()
            if m is not None:
                NSMenu.popUpContextMenu_withEvent_forView_(m, event, self)

    def mouseDragged_(self, event):
        if self.dragging and self.on_resize:
            self.on_resize(self.drag_h0 + NSEvent.mouseLocation().y - self.drag_y0, False)

    def mouseUp_(self, event):
        if self.dragging:
            self.dragging = False
            if self.on_resize:
                self.on_resize(self.pond_h, True)

    # MARK: 绘制

    def drawRect_(self, rect):
        sess = self.session
        if sess is None or sess.state == S.HIDDEN:
            return
        C.pixel_mode()
        b = self.bounds()
        w = b.size.width
        top = L.POND_HEADROOM + L.water_top(sess.level, self.pond_h)
        self._draw_water(w, top, b.size.height)
        if _can_resize(sess) and (self.hover_handle or self.dragging):
            self._draw_handle(w, top)
        if sess.state in (S.WAITING, S.BITE, S.PLAYING):
            self._draw_bobber(sess, w, top, b.size.height)
        if sess.level >= 1.0:
            self._draw_labels(sess, w, top, b.size.height)

    @objc.python_method
    def _draw_water(self, w, top, bottom):
        t = 0.0 if M.reduce_motion() else self.now
        size = L.WATER_TILE * L.WATER_SCALE
        if self.water is not None:
            frame = L.water_frame(t)
            y = top
            while y < bottom:
                for x in L.water_tiles(w, t):
                    C.draw_part(self.water, frame * L.WATER_TILE, 0, L.WATER_TILE, L.WATER_TILE,
                                x, y, size, size)
                y += size
        else:
            C.fill_rect(0, top, w, bottom - top, WATER_BASE)

        # 钓点原版水色 + 阴雨/冬雪氛围微调
        tint = _SPOT_TINT.get(self.spot)
        if tint is not None:
            C.fill_rect(0, top, w, bottom - top, tint[0], tint[1])
        if self.weather == "rainy":
            C.fill_rect(0, top, w, bottom - top, (24, 38, 66), 0.20)
        elif self.weather == "snow":
            C.fill_rect(0, top, w, bottom - top, (30, 56, 108), 0.15)

        # 水面轻天气与季节联动（涟漪 / 落樱 / 漂枫叶 / 慢雪）
        self._draw_water_weather(w, top, bottom, t)

        # 岸边的浪花：一条起伏的亮边
        seg = 8
        x = 0
        while x < w:
            dy = math.sin(x * 0.05 + t * 2.0) * 2.0
            C.fill_rect(x, top + dy - 1, seg, 3, FOAM, 0.75)
            x += seg
        C.fill_rect(0, top + 4, w, 2, (20, 40, 90), 0.25)

    @objc.python_method
    def _draw_water_weather(self, w, top, bottom, t):
        h = max(1.0, bottom - top)
        if h < 12:
            return
        # 按屏幕宽度轻度自适应粒子数量，通栏克制、窄窗不拥挤
        span = max(1, int(round(w / 260.0)))
        if self.weather == "rainy":
            # 水面扩散的像素椭圆雨滴涟漪
            n_rip = min(10, 3 + span * 2)
            for i in range(n_rip):
                ph = (i * 0.43 + t * (0.75 + (i % 3) * 0.18)) % 1.0
                rx = ((i * 0.6180339 + 0.08 + int((i * 0.43 + t * 0.75)) * 0.17) % 0.92 + 0.04) * w
                ry = top + 14 + ((i * 0.37 + 0.15) % 0.76) * max(10.0, h - 22)
                rad = 4.0 + ph * 14.0
                a = (1.0 - ph) * 0.62
                if a > 0.05:
                    C.stroke_oval(rx - rad, ry - rad * 0.34, rad * 2, rad * 0.68, FOAM, a, 1.5)
            # 斜落轻雨丝
            n_rain = min(18, 5 + span * 3)
            for i in range(n_rain):
                u = ((i * 0.6180339 + 0.05) % 1.0)
                ph = (i * 0.29 + t * (1.35 + (i % 3) * 0.2)) % 1.0
                py = top + ph * h
                px = (u * w - ph * 26.0) % w
                if py + 10 < bottom:
                    C.fill_rect(round(px + 2), round(py), 2, 5, (202, 228, 252), 0.58)
                    C.fill_rect(round(px), round(py + 4), 2, 6, (166, 206, 242), 0.50)
            # 春雨/秋雨偶有漂浮落樱/红叶
            if self.season in ("spring", "fall"):
                self._draw_floating_debris(w, top, bottom, t, min(5, 1 + span), self.season)
        elif self.weather == "snow":
            n_snow = min(16, 4 + span * 3)
            for i in range(n_snow):
                u = ((i * 0.6180339 + 0.06) % 1.0)
                sway = math.sin(t * 1.3 + i * 1.9) * 8.0
                px = (u * w + t * 6.0 + sway) % w
                py = top + ((i * 0.31 + t * (0.14 + (i % 3) * 0.04)) % 1.0) * max(8.0, h - 8)
                rx, ry = round(px), round(py)
                if i % 3 == 0:
                    C.fill_rect(rx + 2, ry, 2, 6, (255, 255, 255), 0.88)
                    C.fill_rect(rx, ry + 2, 6, 2, (255, 255, 255), 0.88)
                else:
                    C.fill_rect(rx, ry, 3, 3, (242, 250, 255), 0.78)
        elif self.season in ("spring", "fall"):
            self._draw_floating_debris(w, top, bottom, t, min(7, 2 + span), self.season)

    @objc.python_method
    def _draw_floating_debris(self, w, top, bottom, t, count, season):
        """春晴樱花瓣 / 秋晴枫叶在水面上轻漂，带 1px 淡波纹。"""
        h = max(12.0, bottom - top)
        for i in range(count):
            u = ((i * 0.6180339 + 0.11) % 1.0)
            px = (u * w + t * (9.0 + (i % 3) * 2.5)) % w
            py = top + 14 + ((i * 0.37 + 0.14) % 0.72) * max(8.0, h - 24) + math.sin(t * 1.8 + i) * 2.0
            rx, ry = round(px), round(py)
            if season == "spring":
                C.fill_rect(rx, ry, 6, 3, (255, 206, 224), 0.90)
                C.fill_rect(rx + 2, ry + 2, 4, 2, (242, 134, 174), 0.86)
            else:
                leaf_c = (224, 84, 42) if (i % 2 == 0) else (238, 138, 46)
                C.fill_rect(rx, ry, 6, 4, leaf_c, 0.90)
                C.fill_rect(rx + 2, ry + 1, 2, 2, (252, 194, 88), 0.88)
            C.fill_rect(rx - 2, ry + 6, 10, 1, FOAM, 0.42)

    @objc.python_method
    def _draw_handle(self, w, top):
        """顶边右侧的拖动手柄：两道短横线。"""
        x = w - 64
        for dy in (-3, 2):
            C.fill_rect(x + 1, top + dy + 1, 28, 2, (20, 40, 90), 0.5)
            C.fill_rect(x, top + dy, 28, 2, FOAM, 0.95)

    @objc.python_method
    def _draw_bobber(self, sess, w, top, bottom):
        t = self.now
        bite = sess.state == S.BITE
        x, y = L.bobber_pos(sess.cast_x, w, top, t, bite=bite, cast_y=sess.cast_y, bottom=bottom)
        img = C.image(ui_path("bobber_%d" % sess.bobber)) if self.bobber_styles else None
        if img is None:
            # 代码画的浮漂没有倒影，补一圈往外扩的波纹
            r = 10 + (t * 14) % 14
            C.stroke_oval(x - r, y + 6 - r / 3.0, r * 2, r * 2 / 3.0, FOAM,
                          0.6 * (1 - (r - 10) / 14.0), 1.5)
        if img is not None:
            # 原版浮漂表的「水里」那一半：上面是浮漂，下面是倒影
            size = 16 * L.BOBBER_SCALE
            C.draw(img, x - size / 2.0, y - size * 0.4, size, size)
            head = y - size * 0.4
        else:
            # 没切到贴图：用方块拼一个像素风浮漂（红顶白底）
            px = L.BOBBER_SCALE
            for (cx, cy, rgb) in _BOBBER_PIXELS:
                C.fill_rect(x + (cx - 4.5) * px, y + (cy - 4.5) * px, px, px, rgb)
            head = y - 4.5 * px
        if bite:
            since = t - sess.state_at
            size = L.EXCLAIM_FRAME * L.EXCLAIM_SCALE
            ex, ey = x - size / 2.0, head - 6 - size
            if self.exclaim is not None:
                f = L.exclaim_frame(since)
                C.draw_part(self.exclaim, f * L.EXCLAIM_FRAME, 0, L.EXCLAIM_FRAME, L.EXCLAIM_FRAME,
                            ex, ey, size, size)
            else:
                C.draw_text("！", ex, ey, size, size, C.text_attrs(34, (255, 230, 60), bold=True))

    @objc.python_method
    def _draw_labels(self, sess, w, top, bottom):
        # 左下角：剩余时间和今日战绩（自动去掉系统 Emoji，左侧配原版像素小鱼）
        if self.status_line:
            clean = _strip_emoji(self.status_line)
            attrs = C.text_attrs(12.5, C.C_TEXT, bold=True)
            size = C.text_size(clean, attrs)
            has_icon = self.fish_badge is not None
            icon_gap = 22 if has_icon else 0
            pad_x, bh = 18, 38
            bw, bx = size.width + pad_x * 2 + icon_gap, 14
            by = bottom - bh - 12
            C.draw_box9(self.textbox, bx, by, bw, bh, scale=2)
            if has_icon:
                C.draw(self.fish_badge, bx + pad_x - 2, by + (bh - 18) / 2.0, 18, 18)
            C.draw_text(clean, bx + pad_x + icon_gap, by + (bh - size.height) / 2.0,
                        size.width + 4, size.height + 2, attrs)
        # 中间：操作提示
        hint = _strip_emoji(self.hint if self.now < self.hint_until else _default_hint(sess))
        if hint:
            attrs = C.text_attrs(15, (255, 255, 255), bold=True)
            shadow = C.text_attrs(15, (20, 30, 70), bold=True)
            size = C.text_size(hint, attrs)
            x = (w - size.width) / 2.0
            y = top + min(54, max(14, (bottom - top) / 2.0 - 11))
            C.draw_text(hint, x + 1.5, y + 1.5, size.width + 4, 22, shadow)
            C.draw_text(hint, x, y, size.width + 4, 22, attrs)


def _bobber_pixels():
    """9x9 的备用浮漂：深色描边、红色上半、白色下半。"""
    rows = ["...ooo...",
            "..orrro..",
            ".orrrrro.",
            ".orrrrro.",
            ".owwwwwo.",
            ".owwwwwo.",
            "..owwwo..",
            "...ooo...",
            "........."]
    colors = {"o": (60, 30, 30), "r": (220, 50, 40), "w": (250, 250, 245)}
    return [(cx, cy, colors[ch]) for cy, row in enumerate(rows)
            for cx, ch in enumerate(row) if ch in colors]


_BOBBER_PIXELS = _bobber_pixels()


def _can_resize(sess):
    """只在没抛竿 / 看结果时能拖高度：溜鱼时按住鼠标是在控制绿条。"""
    return sess is not None and sess.level >= 1.0 and sess.state in (S.IDLE, S.RESULT)


def _default_hint(sess):
    return L.default_hint(sess)


class Pond(object):
    """水面窗口。只有水的那一块接收点击，上方留给「！」的空间和其余屏幕都穿透。"""

    def __init__(self, on_click, on_resize=None, on_menu=None):
        self.window = None
        self.view = None
        self.on_click = on_click
        self.on_menu = on_menu
        self.on_resize = on_resize
        self.screen_frame = None     # 水面这一列在屏幕上的范围（宽 = 水面宽，高 = 可见屏幕高）
        self.height = L.POND_HEIGHT
        self.width_mode = L.DEFAULT_WIDTH_MODE
        self.alpha = 1.0
        self._ignoring = True

    def configure(self, height=None, width_mode=None, alpha=None):
        if height is not None:
            self.height = L.clamp_height(height)
        if width_mode is not None:
            self.width_mode = width_mode if width_mode in L.VALID_WIDTH_MODES else L.DEFAULT_WIDTH_MODE
        if alpha is not None:
            self.alpha = max(0.3, min(1.0, float(alpha)))
        if self.window is not None:
            self._layout()

    def _layout(self):
        vf = NSScreen.mainScreen().visibleFrame()      # 已经去掉了 Dock 和菜单栏
        x, w = L.pond_span(vf.origin.x, vf.size.width, self.width_mode)
        self.screen_frame = NSMakeRect(x, vf.origin.y, w, vf.size.height)
        h = self.height + L.POND_HEADROOM
        rect = NSMakeRect(x, vf.origin.y, w, h)
        if self.window is None:
            self.window = C.overlay_window(rect, click_through=True)
            self.view = PondView.alloc().initWithFrame_(NSMakeRect(0, 0, w, h))
            self.view.on_click = self.on_click
            self.view.on_menu = self.on_menu
            self.view.on_resize = self.on_resize
            self.window.setContentView_(self.view)
        else:
            self.window.setFrame_display_(rect, True)
            self.view.setFrame_(NSMakeRect(0, 0, w, h))
        self.view.pond_h = self.height
        self.window.setAlphaValue_(self.alpha)

    def attach(self, sess):
        self._layout()
        self.view.session = sess
        self.window.orderFrontRegardless()

    def hide(self):
        if self.window is not None:
            self.window.orderOut_(None)
            self.window.setIgnoresMouseEvents_(True)
            self._ignoring = True
            self.view.dragging = False

    @property
    def visible(self):
        return self.window is not None and self.window.isVisible()

    def width(self):
        return self.screen_frame.size.width if self.screen_frame else 1440.0

    def flash(self, text, now, seconds=1.8):
        if self.view is not None:
            self.view.hint = text
            self.view.hint_until = now + seconds

    def _water_h(self):
        sess = self.view.session if self.view is not None else None
        return self.height * L.ease_out(sess.level) if sess else 0.0

    def contains(self, mouse):
        """鼠标是否在水面（含顶边手柄）上。"""
        if not self.visible:
            return False
        vf = self.screen_frame
        return (vf.origin.x <= mouse.x <= vf.origin.x + vf.size.width
                and vf.origin.y <= mouse.y <= vf.origin.y + self._water_h() + L.HANDLE_ZONE)

    def update(self, now, status_line, mouse, spot=None, season=None, weather=None):
        """每帧调用：刷新画面（含钓点水色与天气氛围），并按鼠标是否在水上决定窗口穿不穿透。"""
        if not self.visible:
            return
        v = self.view
        v.now = now
        v.status_line = status_line
        if spot is not None:
            v.spot = spot
        if season is not None:
            v.season = season
        if weather is not None:
            v.weather = weather
        sess = v.session
        ready = sess is not None and sess.level >= 1.0
        over = self.contains(mouse)
        top_y = self.screen_frame.origin.y + self._water_h()
        v.hover_handle = _can_resize(sess) and over and abs(mouse.y - top_y) <= L.HANDLE_ZONE
        ignore = not ((over and ready) or v.dragging)
        if ignore != self._ignoring:
            self._ignoring = ignore
            self.window.setIgnoresMouseEvents_(ignore)
        v.setNeedsDisplay_(True)

    def water_top_screen_y(self):
        """水面顶端在屏幕坐标（左下原点）里的 y。"""
        return self.screen_frame.origin.y + self.height
