# -*- coding: utf-8 -*-
"""Mac 版星露谷风格对话框：原版说明框 + 原版箭头 + 原版按钮框，代替系统的 NSAlert。

细节打磨：
    - 聚焦输入框右侧带清晰的 2px 像素竖线光标（0.55s 闪烁，尊重系统「减少动态效果」时常亮）
    - 悬停高亮、按钮/箭头按下 1px 轻下沉、数值变更暖金微脉冲确认
    - 弹窗轻淡入（140ms ease_out），空闲零空转开销
"""
import time

import objc
from Cocoa import NSApplication, NSMakeRect, NSTrackingArea, NSView

from ..gamecontent import ui_path
from . import common as C
from . import dialog_model as D
from . import motion as M

KEY_NAMES = {123: "left", 124: "right", 125: "down", 126: "up", 48: "tab", 36: "enter",
             76: "enter", 53: "esc", 51: "backspace"}
SHIFT = 1 << 17
TRACKING = 0x01 | 0x02 | 0x80 | 0x200


class DialogView(NSView):

    def initWithFrame_(self, frame):
        self = objc.super(DialogView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.model = None
        self.rects = {}
        self.on_button = None
        self.close_rect = None
        self.hover = None             # (kind, val) 或 ("close", None)
        self.pressed = None           # 按下中的控件，松手恢复
        self.focus_since = time.monotonic()
        self.field_pulses = []        # 每个输入框独立的数值确认脉冲
        self.last_caret_on = True
        self.textbox = C.image(ui_path("textbox"))
        self.arrows = (C.image(ui_path("arrow_l")), C.image(ui_path("arrow_r")))
        try:
            area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
                frame, TRACKING, self, None)
            self.addTrackingArea_(area)
        except Exception:
            pass
        return self

    def isFlipped(self):
        return True

    def acceptsFirstResponder(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    @objc.python_method
    def _ensure_pulses(self):
        n = len(self.model.fields) if self.model is not None else 0
        while len(self.field_pulses) < n:
            self.field_pulses.append(M.Pulse(0.22))

    @objc.python_method
    def _fire_field(self, idx):
        self._ensure_pulses()
        if 0 <= idx < len(self.field_pulses):
            self.field_pulses[idx].fire()

    @objc.python_method
    def _hit_any(self, p):
        if C.in_rect(p, self.close_rect):
            return ("close", None)
        return self.model.hit(self.rects, p.x, p.y) if self.model is not None else None

    def mouseMoved_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        h = self._hit_any(p)
        if h != self.hover:
            self.hover = h
            self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        if self.hover is not None or self.pressed is not None:
            self.hover = None
            self.pressed = None
            self.setNeedsDisplay_(True)

    def keyDown_(self, event):
        name = KEY_NAMES.get(event.keyCode(), "")
        if C.is_close_key(event) and name != "esc":
            name = "esc"
        chars = event.characters() or ""
        before = [(f.value, f.typed) for f in self.model.fields]
        key = self.model.key(name, chars[:1], bool(event.modifierFlags() & SHIFT))
        self.focus_since = time.monotonic()
        after = [(f.value, f.typed) for f in self.model.fields]
        for i, (b, a) in enumerate(zip(before, after)):
            if b != a:
                self._fire_field(i)
        self.setNeedsDisplay_(True)
        if key and self.on_button:
            self.on_button(key)

    def mouseDown_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        h = self._hit_any(p)
        self.pressed = h
        if C.in_rect(p, self.close_rect):
            self.pressed = None
            if self.on_button:
                self.on_button(self.model.cancel_key())
            return
        before = [(f.value, f.typed) for f in self.model.fields]
        key = self.model.click(self.rects, p.x, p.y, bool(event.modifierFlags() & SHIFT))
        self.focus_since = time.monotonic()
        after = [(f.value, f.typed) for f in self.model.fields]
        for i, (b, a) in enumerate(zip(before, after)):
            if b != a:
                self._fire_field(i)
        self.setNeedsDisplay_(True)
        if key:
            self.pressed = None
            if self.on_button:
                self.on_button(key)
            return
        if h is None:
            C.drag_window(self, event)

    def mouseUp_(self, event):
        if self.pressed is not None:
            self.pressed = None
            self.setNeedsDisplay_(True)

    @objc.python_method
    def tick(self, now):
        """仅在光标状态切换或数值脉冲活跃时触发重绘，零多余刷新。"""
        if self.model is None:
            return
        self._ensure_pulses()
        dirty = any(p.active(now) for p in self.field_pulses)
        if self.model.fields:
            caret_on = M.caret_visible(self.focus_since, now)
            if caret_on != self.last_caret_on:
                self.last_caret_on = caret_on
                dirty = True
        if dirty:
            self.setNeedsDisplay_(True)

    def drawRect_(self, rect):
        C.pixel_mode()
        b = self.bounds()
        m = self.model
        if m is None:
            return
        self._ensure_pulses()
        now = time.monotonic()
        C.draw_box9(self.textbox, 0, 0, b.size.width, b.size.height, scale=4)
        self.close_rect = C.draw_close(b.size.width - C.CLOSE_SIZE - 14, 14)
        r = self.rects
        x, y, w, h = r["title"]
        C.draw_text(m.title, x, y, w, h, C.text_attrs(18, C.C_TEXT, bold=True))
        if "text" in r:
            x, y, w, h = r["text"]
            C.draw_text(m.text, x, y, w, h, C.text_attrs(12.5, C.C_TEXT))
        caret_on = M.caret_visible(self.focus_since, now)
        self.last_caret_on = caret_on
        for i, f in enumerate(m.fields):
            x, y, w, h = r["label%d" % i]
            C.draw_text("%s  %d–%d" % (f.label, f.lo, f.hi), x, y, w, h, C.text_attrs(13, C.C_TEXT))
            for name, img in (("prev", self.arrows[0]), ("next", self.arrows[1])):
                ax, ay, aw, ah = r["%s%d" % (name, i)]
                dy = 1.0 if self.pressed == (name, i) else 0.0
                if self.hover == (name, i):
                    C.fill_rect(ax - 2, ay - 2, aw + 4, ah + 4, (255, 244, 210), 0.35)
                if img is not None:
                    C.draw(img, ax, ay + dy, aw, ah)
                else:
                    C.draw_text("◀" if name == "prev" else "▶", ax, ay + 4 + dy, aw, ah,
                                C.text_attrs(18, C.C_TEXT, align="center"))
            vx, vy, vw, vh = r["value%d" % i]
            C.draw_box9(self.textbox, vx, vy, vw, vh, scale=2, fallback_step=2)
            focused = i == m.focus
            # 聚焦框微暖高光 + 数值变更暖金短脉冲
            pulse = self.field_pulses[i].level(now) if i < len(self.field_pulses) else 0.0
            if focused or pulse > 0.0:
                alpha = min(0.65, (0.30 if focused else 0.0) + pulse * 0.40)
                C.fill_rect(vx + 6, vy + 6, vw - 12, vh - 12, (255, 244, 198), alpha)
            shown = f.shown()
            val_attrs = C.text_attrs(15, C.C_TEXT, bold=True, align="center")
            C.draw_text(shown, vx, vy + 11, vw, 20, val_attrs)
            if focused:
                # 清晰的 2px 像素竖线输入光标，贴在当前数字右侧，一眼看得出可直接键盘输入
                if caret_on:
                    tw = C.text_size(shown, C.text_attrs(15, C.C_TEXT, bold=True)).width
                    cx = min(vx + vw - 11, round(vx + vw / 2.0 + tw / 2.0 + 2.0))
                    C.fill_rect(cx, vy + 11, 2, 18, C.C_TEXT, 0.92)
                C.fill_rect(vx + 14, vy + vh - 8, vw - 28, 2, C.C_EDGE_GOLD)
        if "hint" in r:
            x, y, w, h = r["hint"]
            C.draw_text(D.FIELD_HINT, x, y, w, h, C.text_attrs(10.5, C.C_EDGE_MID))
        primary = m.default_key()
        for label, key in m.buttons:
            bx, by, bw, bh = r["btn:" + key]
            hov = self.hover == ("btn", key)
            dy = 1.0 if self.pressed == ("btn", key) else 0.0
            C.draw_box9(self.textbox, bx, by + dy, bw, bh, scale=2, fallback_step=2)
            if key == primary:
                C.fill_rect(bx + 6, by + 6 + dy, bw - 12, bh - 12, (255, 240, 190), 0.42 if hov else 0.30)
                C.fill_rect(bx + 14, by + bh - 8 + dy, bw - 28, 2, C.C_EDGE_GOLD)
            elif hov:
                C.fill_rect(bx + 6, by + 6 + dy, bw - 12, bh - 12, (255, 244, 214), 0.32)
            C.draw_fit(label, bx + 16, by + 12 + dy, bw - 32, 14,
                       C.C_TEXT if (key == primary or hov) else C.C_EDGE_MID, key == primary, "center")


class GameDialog(object):
    """弹一个原版风格的对话框。点了按钮（或回车 / Esc）就关掉，回调 on_done(按钮 key, [数值…])。"""

    def __init__(self, model, on_done=None):
        self.model = model
        self.on_done = on_done
        self.window = None
        self.view = None
        self._alpha = M.Tween(1.0)

    def show(self):
        h, rects = self.model.layout(
            lambda text, width: C.text_height(text, C.text_attrs(12.5, C.C_TEXT), width))
        win = C.game_window(D.W + 24, h + 24, self.model.title)
        self.view = DialogView.alloc().initWithFrame_(NSMakeRect(12, 6, D.W, h))
        self.view.model = self.model
        self.view.rects = rects
        self.view.on_button = self._done
        content = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, D.W + 24, h + 24))
        content.addSubview_(self.view)
        win.setContentView_(content)
        win.center()
        self.window = win
        now = time.monotonic()
        self._alpha.snap(0.0)
        self._alpha.to(1.0, now, M.DUR_FAST)
        try:
            win.setAlphaValue_(self._alpha.value(now))
        except Exception:
            pass
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        win.makeKeyAndOrderFront_(None)
        win.makeFirstResponder_(self.view)
        return self

    def update(self, now):
        """由主循环轻驱动：处理出现淡入、输入光标闪烁与数值微脉冲。"""
        if not self.visible:
            return
        if self._alpha.active(now):
            try:
                self.window.setAlphaValue_(self._alpha.value(now))
            except Exception:
                pass
        else:
            try:
                if self._alpha.target >= 0.99:
                    self.window.setAlphaValue_(1.0)
            except Exception:
                pass
        if self.view is not None:
            self.view.tick(now)

    def _done(self, key):
        if self.window is not None:
            self.window.orderOut_(None)
        if self.on_done:
            self.on_done(key, self.model.values())

    @property
    def visible(self):
        return self.window is not None and self.window.isVisible()
