# -*- coding: utf-8 -*-
"""星露谷原版木框右键菜单：取代系统灰底 NSMenu（用于水面右键、桌面农田右键）。

与 HUD / 图鉴 / 小镇商店保持 100% 同一套视觉和动效语言：
    - 原版九宫格羊皮纸木框 + 清晰原版游戏字体 + 暖棕细分隔线
    - 自动清洗系统 Emoji，子菜单（换钓点 / 水面）原地平滑切换带「◀ 返回」
    - 统一克制动效（110ms ease_out 轻浮现 + 按下 1px 微沉，尊重系统「减少动态效果」）
    - 自动判断屏幕边缘（水面靠屏幕底部时自动在鼠标上方展开，绝不出屏）
"""
import time

import objc
from Cocoa import NSEvent, NSMakeRect, NSScreen, NSTrackingArea, NSView

from ..gamecontent import ui_path
from . import common as C
from . import motion as M

PAD = 14
ROW_H = 30
LABEL_H = 22
SEP_H = 9
HEADER_H = 38
MIN_W = 216
MAX_W = 286
POPUP_LEVEL = 26
TRACKING = 0x01 | 0x02 | 0x80 | 0x200
MOUSE_DOWN_MASK = (1 << 1) | (1 << 3)
KEY_ESC = 53


def _clean_title(text):
    """去掉系统菜单残留的彩色 Emoji，保持纯正星露谷视觉。"""
    for ch in ("🍅", "🐟", "🎣", "🔒", "⏸"):
        text = text.replace(ch, "")
    return " ".join(text.split())


def _measure_page(items, has_back=False):
    w = MIN_W
    h = PAD * 2 + (HEADER_H if has_back else 0)
    for it in items:
        if it is None:
            h += SEP_H
            continue
        txt = _clean_title(it.title)
        is_lbl = (not it.enabled) and it.children is None
        h += LABEL_H if is_lbl else ROW_H
        tw = C.text_size(txt, C.text_attrs(12.0, C.C_TEXT, bold=bool(it.checked))).width
        extra = 52 + (18 if it.children is not None else 0)
        w = max(w, min(MAX_W, int(tw + extra + PAD * 2)))
    return int(w), int(h)


class ContextMenuView(NSView):

    def initWithFrame_(self, frame):
        self = objc.super(ContextMenuView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.stack = []               # [(title, [MM.Item | None])]
        self.hits = []                # [(idx, kind, payload, (x, y, w, h))]
        self.hover_key = None
        self.pressed_key = None
        self.on_pick = None           # on_pick(kind, payload)
        self.textbox = C.image(ui_path("textbox"))
        self.arrow_l = C.image(ui_path("arrow_l"))
        self.arrow_r = C.image(ui_path("arrow_r"))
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
            if event.keyCode() == KEY_ESC and self.on_pick:
                self.on_pick("esc", None)
        except Exception:
            pass

    @objc.python_method
    def _find_hit(self, p):
        for key, kind, payload, (x, y, w, h) in reversed(self.hits):
            if x <= p.x <= x + w and y <= p.y <= y + h:
                return key, kind, payload
        return None, None, None

    def mouseMoved_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        key, _, _ = self._find_hit(p)
        if key != self.hover_key:
            self.hover_key = key
            self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        if self.hover_key is not None or self.pressed_key is not None:
            self.hover_key = None
            self.pressed_key = None
            self.setNeedsDisplay_(True)

    def mouseDown_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        key, kind, payload = self._find_hit(p)
        self.pressed_key = key
        self.setNeedsDisplay_(True)
        if kind and self.on_pick:
            self.pressed_key = None
            self.on_pick(kind, payload)

    def mouseUp_(self, event):
        if self.pressed_key is not None:
            self.pressed_key = None
            self.setNeedsDisplay_(True)

    def drawRect_(self, rect):
        if not self.stack:
            return
        C.pixel_mode()
        b = self.bounds()
        w, h = b.size.width, b.size.height
        C.draw_box9(self.textbox, 0, 0, w, h, scale=3)
        self.hits = []
        title, items = self.stack[-1]
        y = PAD
        inner_w = w - PAD * 2

        if len(self.stack) > 1:
            bx, by, bw, bh = PAD + 4, y + 2, 68, 26
            hov = self.hover_key == "back"
            dy = 1.0 if self.pressed_key == "back" else 0.0
            C.draw_box9(self.textbox, bx, by + dy, bw, bh, scale=1.5, fallback_step=2)
            if hov:
                C.fill_rect(bx + 4, by + 4 + dy, bw - 8, bh - 8, (255, 244, 214), 0.35)
            if self.arrow_l is not None:
                C.draw(self.arrow_l, bx + 8, by + 7 + dy, 12, 11)
            else:
                C.draw_text("◀", bx + 8, by + 5 + dy, 12, 16, C.text_attrs(11, C.C_TEXT))
            C.draw_text("返回", bx + 25, by + 4 + dy, 36, 17, C.text_attrs(11.0, C.C_TEXT, bold=True))
            self.hits.append(("back", "back", None, (bx, by, bw, bh)))
            C.draw_text(_clean_title(title), PAD + 76, by + 4, inner_w - 82, 18,
                        C.text_attrs(12.5, C.C_TEXT, bold=True, align="right"))
            C.fill_rect(PAD + 4, y + HEADER_H - 4, inner_w - 8, 1, C.C_EDGE_INNER)
            y += HEADER_H

        for idx, it in enumerate(items):
            if it is None:
                C.fill_rect(PAD + 4, y + SEP_H // 2, inner_w - 8, 1, C.C_EDGE_INNER)
                y += SEP_H
                continue
            txt = _clean_title(it.title)
            is_lbl = (not it.enabled) and it.children is None
            if is_lbl:
                C.draw_fit(txt, PAD + 8, y + 3, inner_w - 16, 10.5, C.C_EDGE_MID, align=None)
                y += LABEL_H
                continue

            key = "row:%d" % idx
            hov = self.hover_key == key
            dy = 1.0 if self.pressed_key == key else 0.0
            if it.checked:
                C.fill_rect(PAD + 2, y + 2, inner_w - 4, ROW_H - 4, (255, 240, 192), 0.55)
            if hov:
                C.fill_rect(PAD + 2, y + 2, inner_w - 4, ROW_H - 4, C.C_EDGE_INNER, 0.30)

            tx = PAD + 10
            if it.checked is not None:
                if it.checked:
                    C.fill_rect(PAD + 8, y + 11 + dy, 7, 7, C.C_EDGE_GOLD)
                    C.fill_rect(PAD + 10, y + 13 + dy, 3, 3, (255, 244, 196))
                else:
                    C.fill_rect(PAD + 9, y + 12 + dy, 5, 5, C.C_EDGE_INNER)
                tx = PAD + 22

            rw = inner_w - (tx - PAD) - (22 if it.children is not None else 8)
            C.draw_fit(txt, tx, y + 6 + dy, rw, 12.0,
                       C.C_TEXT if (it.enabled or it.children is not None) else (150, 110, 90),
                       bold=bool(it.checked or hov), align=None)

            if it.children is not None:
                if self.arrow_r is not None:
                    C.draw(self.arrow_r, PAD + inner_w - 18, y + 10 + dy, 10, 9)
                else:
                    C.draw_text("▸", PAD + inner_w - 16, y + 6 + dy, 12, 16, C.text_attrs(11, C.C_EDGE_MID))
                self.hits.append((key, "sub", (txt, it.children), (PAD, y, inner_w, ROW_H)))
            elif it.action:
                self.hits.append((key, "act", (it.action, it.arg), (PAD, y, inner_w, ROW_H)))
            y += ROW_H


class StardewContextMenu(object):
    """星露谷木框右键弹出菜单控制器：统一浮现/切页动效、外点/Esc 自动收起。"""

    def __init__(self, on_action):
        self.on_action = on_action        # on_action(action, arg)
        self.window = None
        self.view = None
        self.items = []
        self._monitors = []
        self._alpha = M.Tween(1.0)
        self._slide = M.Tween(0.0)
        self._target_y = 0.0

    @property
    def visible(self):
        return self.window is not None and self.window.isVisible()

    def show(self, items, at=None):
        self.items = list(items or [])
        w, h = _measure_page(self.items, has_back=False)
        x, y = self._place(w, h, at=at)
        self._target_y = y
        now = time.monotonic()
        self._alpha.snap(0.0)
        self._alpha.to(1.0, now, 0.11)
        self._slide.snap(-4.0)
        self._slide.to(0.0, now, 0.11)
        rect = NSMakeRect(x, y + self._slide.value(now), w, h)
        if self.window is None:
            self.window = C.overlay_window(rect, click_through=False)
            try:
                self.window.setHasShadow_(True)
                self.window.setLevel_(POPUP_LEVEL)
            except Exception:
                pass
            self.view = ContextMenuView.alloc().initWithFrame_(NSMakeRect(0, 0, w, h))
            self.view.on_pick = self._handle
            self.window.setContentView_(self.view)
        else:
            self.window.setFrame_display_(rect, True)
            self.view.setFrame_(NSMakeRect(0, 0, w, h))
        self.view.stack = [("", self.items)]
        self.view.hover_key = None
        self.view.pressed_key = None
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
        return self

    def hide(self):
        self._remove_dismiss()
        if self.window is not None:
            self.window.orderOut_(None)

    def update(self, now):
        """由主循环轻驱动：浮现动画结束后立刻静止，0 空转开销。"""
        if not self.visible:
            return
        moving = self._alpha.active(now) or self._slide.active(now)
        if not moving:
            return
        try:
            self.window.setAlphaValue_(self._alpha.value(now))
            f = self.window.frame()
            ny = round(self._target_y + self._slide.value(now))
            if abs(f.origin.y - ny) >= 0.5:
                self.window.setFrame_display_(NSMakeRect(f.origin.x, ny, f.size.width, f.size.height), True)
        except Exception:
            pass

    def _resize_current(self):
        if self.window is None or not self.view.stack:
            return
        _, items = self.view.stack[-1]
        w, h = _measure_page(items, has_back=len(self.view.stack) > 1)
        f = self.window.frame()
        vf = NSScreen.mainScreen().visibleFrame()
        x = max(vf.origin.x + 8, min(vf.origin.x + vf.size.width - w - 8, f.origin.x))
        # 靠底边时保持底边锚定，靠顶边时保持顶边锚定
        if f.origin.y < vf.origin.y + vf.size.height * 0.45:
            y = max(vf.origin.y + 8, min(vf.origin.y + vf.size.height - h - 8, f.origin.y))
        else:
            top = f.origin.y + f.size.height
            y = max(vf.origin.y + 8, min(vf.origin.y + vf.size.height - h - 8, top - h))
        self._target_y = y
        self.window.setFrame_display_(NSMakeRect(round(x), round(y), w, h), True)
        self.view.setFrame_(NSMakeRect(0, 0, w, h))
        self.view.hover_key = None
        self.view.setNeedsDisplay_(True)

    def _place(self, w, h, at=None):
        vf = NSScreen.mainScreen().visibleFrame()
        m = at if at is not None else NSEvent.mouseLocation()
        x = m.x + 4
        # 默认在鼠标上方展开（水面位于屏幕底部，向上展开最顺手不遮挡）
        y = m.y + 6
        if y + h > vf.origin.y + vf.size.height - 8:
            y = m.y - h - 6
        x = max(vf.origin.x + 8, min(vf.origin.x + vf.size.width - w - 8, x))
        y = max(vf.origin.y + 8, min(vf.origin.y + vf.size.height - h - 8, y))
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

    def _handle(self, kind, payload):
        if kind == "esc":
            if len(self.view.stack) > 1:
                self.view.stack.pop()
                self._resize_current()
            else:
                self.hide()
            return
        if kind == "back":
            if len(self.view.stack) > 1:
                self.view.stack.pop()
                self._resize_current()
            return
        if kind == "sub":
            self.view.stack.append(payload)
            self._resize_current()
            return
        if kind == "act":
            act, arg = payload
            self.hide()
            if self.on_action:
                self.on_action(act, arg)
