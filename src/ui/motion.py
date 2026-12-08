# -*- coding: utf-8 -*-
"""全项目统一的克制动效语言（纯逻辑为主，自动尊重 macOS「减少动态效果」）。

标准：
    - 一套曲线：与 layout.ease_out 一致的 Cubic Out（快起轻落），收起用轻 Quadratic In
    - 三档节奏：DUR_MICRO 90ms（微反馈/标签）、DUR_FAST 140ms（浮现/切页/高度）、DUR_NUM 280ms（金币/进度）
    - 可打断：Tween.to() 永远从当前中间值接续到新目标，不跳帧、不重排
    - 零空转开销：active(now) 结束后外部立刻停止重绘，静止态 0% CPU
    - 无障碍：尊重系统「减少动态效果」，开启后位移/闪烁自动降级为瞬时或静态清晰态
"""
import time

DUR_MICRO = 0.09
DUR_FAST = 0.14
DUR_NUM = 0.28

_rm_override = None       # 测试或手动覆盖：True / False / None
_rm_cache = (0.0, False)


def set_reduce_motion_override(val):
    global _rm_override
    _rm_override = None if val is None else bool(val)


def reduce_motion(now=None):
    """查询 macOS「辅助功能 → 显示 → 减少动态效果」，缓存 5 秒避免高频 ObjC 调用。"""
    if _rm_override is not None:
        return _rm_override
    t = time.monotonic() if now is None else now
    ts, cached = _rm_cache
    if t - ts < 5.0:
        return cached
    val = False
    try:
        from Cocoa import NSWorkspace
        ws = NSWorkspace.sharedWorkspace()
        if hasattr(ws, "accessibilityDisplayShouldReduceMotion"):
            val = bool(ws.accessibilityDisplayShouldReduceMotion())
    except Exception:
        val = False
    globals()["_rm_cache"] = (t, val)
    return val


def ease_out(t):
    t = 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)
    return 1.0 - (1.0 - t) ** 3


def ease_in(t):
    t = 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)
    return t * t


class Tween(object):
    """可打断单值缓动器：状态变化有来有去，结束即静止不耗性能。"""
    __slots__ = ("_start", "_end", "_t0", "_dur", "_ease")

    def __init__(self, initial=0.0):
        v = float(initial)
        self._start = v
        self._end = v
        self._t0 = 0.0
        self._dur = 0.0
        self._ease = ease_out

    @property
    def target(self):
        return self._end

    def snap(self, value):
        v = float(value)
        self._start = self._end = v
        self._dur = 0.0

    def to(self, target, now=None, duration=DUR_FAST, ease=ease_out):
        now = time.monotonic() if now is None else now
        t = float(target)
        cur = self.value(now)
        if abs(t - cur) < 1e-4 or duration <= 0.0 or reduce_motion(now):
            self.snap(t)
            return
        self._start = cur
        self._end = t
        self._t0 = now
        self._dur = float(duration)
        self._ease = ease

    def value(self, now=None):
        if self._dur <= 0.0:
            return self._end
        now = time.monotonic() if now is None else now
        u = (now - self._t0) / self._dur
        if u >= 1.0:
            self._start = self._end
            self._dur = 0.0
            return self._end
        if u <= 0.0:
            return self._start
        return self._start + (self._end - self._start) * self._ease(u)

    def active(self, now=None):
        if self._dur <= 0.0:
            return False
        now = time.monotonic() if now is None else now
        if now - self._t0 >= self._dur:
            self._start = self._end
            self._dur = 0.0
            return False
        return True


class Pulse(object):
    """短促高光脉冲（用于数字更新/买进卖出确认），1 -> 0 柔和淡退。"""
    __slots__ = ("_t0", "_dur")

    def __init__(self, duration=0.26):
        self._t0 = -1e9
        self._dur = float(duration)

    def fire(self, now=None):
        now = time.monotonic() if now is None else now
        self._t0 = -1e9 if reduce_motion(now) else now

    def level(self, now=None):
        now = time.monotonic() if now is None else now
        dt = now - self._t0
        if dt < 0.0 or dt >= self._dur:
            return 0.0
        return 1.0 - ease_out(dt / self._dur)

    def active(self, now=None):
        return self.level(now) > 0.001


def caret_visible(focused_since, now=None):
    """输入框光标闪烁：输入/聚焦后先常亮 0.35s 防止打字闪丢，之后 0.55s 交替闪烁；减少动态效果时常亮。"""
    now = time.monotonic() if now is None else now
    if reduce_motion(now):
        return True
    dt = max(0.0, now - focused_since)
    if dt < 0.35:
        return True
    return int((dt - 0.35) / 0.55) % 2 == 0
