# -*- coding: utf-8 -*-
"""Mac 星露谷木框 HUD 的纯逻辑与数据层（不依赖 Cocoa，方便测试）。

包含三个轻彩蛋的数据计算：
    1. 状态牌随季节 / 天气变脸（雨天微蓝、雪天清冷、晴天按四季微调暖调 + 星露谷风味小语）
    2. 图鉴 / 农田 / 钓具店 / 钓点的原版像素金星轻提醒（此刻有未收录新鱼、作物成熟、可升级）
    3. 去功能说明腔的星露谷统一轻文案（零 Apple Emoji）
"""
import time

from .. import farm as farmlib
from .. import fishdata, gear as gearlib, pomodoro, prefs, progression, world
from .. import session as S
from . import layout as L
from . import menu_model as MM

W = 324
PAD = 18
INNER_W = W - PAD * 2

WEATHER_NAME = {"sunny": "晴天", "rainy": "小雨", "snow": "飘雪"}
SEASON_MODES = [("real", "现实"), ("spring", "春"), ("summer", "夏"), ("fall", "秋"), ("winter", "冬")]

# 彩蛋 1：星露谷暖羊皮纸同色系状态牌色板（不再使用突兀冷蓝块，与木框和金币槽浑然一体）
# (浅槽底色, 柔边色, 风味短语色, 星露谷风味短语)
_WEATHER_THEMES = {
    "rainy":        ((240, 226, 204), (154, 124, 98),  (74, 98, 124),  "雨天河鱼正活跃"),
    "snow":         ((246, 238, 222), (162, 138, 116), (82, 104, 128), "雪落无声，宜垂钓"),
    "sunny:spring": ((255, 238, 204), (186, 134, 78),  (98, 128, 48),  "春风和煦，水色正好"),
    "sunny:summer": ((255, 233, 186), (196, 132, 60),  (172, 92, 12),  "夏日晴朗，浅水鱼多"),
    "sunny:fall":   ((252, 226, 188), (182, 110, 62),  (156, 66, 32),  "秋高气爽，宜收成"),
    "sunny:winter": ((248, 234, 210), (164, 132, 102), (96, 104, 118), "冬日微晴，静待咬钩"),
}


def weather_theme(season, weather):
    """返回 dict(bg, border, accent, weather_zh, season_zh, note, weather, season)。"""
    key = weather if weather in ("rainy", "snow") else ("sunny:" + (season or "spring"))
    bg, border, accent, note = _WEATHER_THEMES.get(key, _WEATHER_THEMES["sunny:spring"])
    return {
        "season": season or "spring",
        "weather": weather or "sunny",
        "season_zh": fishdata.SEASON_ZH.get(season, "春"),
        "weather_zh": WEATHER_NAME.get(weather, "晴天"),
        "bg": bg,
        "border": border,
        "accent": accent,
        "note": note,
    }


def _clock(secs):
    s = int(max(0.0, secs) + 0.999)
    return "%02d:%02d" % divmod(s, 60)


def _phase_total(pomo):
    if pomo.phase == pomodoro.FOCUS:
        return max(1.0, float(pomo.focus))
    if pomo.phase == pomodoro.LONG_BREAK:
        return max(1.0, float(pomo.long_break))
    if pomo.phase == pomodoro.BREAK:
        return max(1.0, float(pomo.short_break))
    return 1.0


def uncaught_now(app, season=None, game_time=None, weather=None):
    """彩蛋 2（图鉴 & 钓点轻提醒）：统计各已解锁钓点此刻出没、且图鉴尚未收录的新鱼。

    返回 (by_spot: {spot_key: [Fish]}, total_unique_count: int)。
    """
    fish_list = getattr(app, "fish_list", None) or []
    col = getattr(app, "collection", None)
    if not fish_list or col is None:
        return {}, 0
    species = col.caught_species()
    caught_ids = set(col.fish.keys())
    w_raw = weather if weather is not None else world.today_weather()
    fw = world.fish_weather(w_raw)
    season = season or fishdata.season_of()
    game_time = game_time if game_time is not None else fishdata.game_time_of()

    by_spot = {}
    unique = set()
    for key in world.SPOT_KEYS:
        if not world.is_unlocked(key, species):
            continue
        pool = fishdata.candidates(fish_list, season=season, game_time=game_time,
                                   weather=fw, ids=world.spot_fish(key), level=col.level)
        fresh = [f for f in pool if f.id not in caught_ids]
        by_spot[key] = fresh
        for f in fresh:
            unique.add(f.id)
    return by_spot, len(unique)


def farm_status(app):
    """彩蛋 2（农田轻提醒）：汇总农田当前生长状态、摘要与悬停详情。"""
    if not app._farm_on() or getattr(app, "farm", None) is None:
        return {"enabled": False, "badge": False, "short": "", "detail": "", "harvest_id": None}
    farm = app.farm
    col = app.collection
    name_of = getattr(app, "_item_name", str)
    mature = 0
    growing = 0
    empty = 0
    first_harvest = None
    parts = []
    for i in range(farm.size):
        info = farm.info(i)
        if info is None:
            empty += 1
            continue
        if first_harvest is None:
            first_harvest = info["harvest"]
        cname = name_of(info["harvest"])
        if info["mature"]:
            mature += 1
            parts.append("%s已熟" % cname)
        else:
            growing += 1
            parts.append("%s %d/%d" % (cname, info["days"], info["total"]))

    has_seeds = any(col.count(s) > 0 for s in farmlib.CROPS)
    if mature > 0:
        short = "可收获 %d 份" % mature if mature > 1 else "可收获"
        badge = True
    elif growing > 0:
        short = "生长中"
        badge = False
    elif has_seeds:
        short = "待播种"
        badge = True
    else:
        short = "空地"
        badge = False

    if parts:
        detail = " · ".join(parts[:3])
    elif has_seeds:
        detail = "背包里有种子，开始专注自动播种"
    else:
        detail = "空地 %d 块，去小镇商店买点当季种子" % empty

    return {
        "enabled": True,
        "badge": badge,
        "short": short,
        "detail": detail,
        "harvest_id": first_harvest,
        "mature": mature,
        "growing": growing,
    }


def shop_status(app):
    """彩蛋 2（小镇商店轻提醒）：出货箱有货待卖、或可升级鱼竿/扩建农田时给小金星提示。"""
    revealed = MM.shop_revealed(app)
    col = app.collection
    if not revealed:
        return {"revealed": False, "badge": False, "short": "", "detail": "", "rod": "bamboo",
                "ship_count": 0, "ship_gold": 0}
    g = gearlib.Gear(col.gear)
    ship_cnt, ship_val = col.shipping_total()
    can_upgrade = False
    upgrade_tip = "威利钓具 · 皮埃尔种子（金币 %sg）" % format(col.gold, ",")
    for rod_key in ("fiberglass", "iridium"):
        st, _ = g.shop_state(rod_key, col.level, col.gold)
        if st == "buy":
            can_upgrade = True
            upgrade_tip = "可升级%s · 亦可购买当季种子" % gearlib.rod_name(rod_key)
            break
    if not can_upgrade and farmlib.expand_state(col)[0] == "buy":
        can_upgrade = True
        upgrade_tip = "可以扩建农田到 6 块地了"

    if ship_cnt > 0:
        short = "待卖 %sg" % format(ship_val, ",")
        detail = "出货箱有 %d 件待结算（+%sg）· 点此进店" % (ship_cnt, format(ship_val, ","))
        badge = True
    else:
        short = "可升级" if can_upgrade else ("Lv.%d" % col.level)
        detail = upgrade_tip
        badge = can_upgrade
    return {
        "revealed": True,
        "badge": badge,
        "short": short,
        "detail": detail,
        "rod": g.rod,
        "ship_count": ship_cnt,
        "ship_gold": ship_val,
    }


def build_snapshot(app, page="main", now=None, season=None, game_time=None, weather=None):
    """构建 HUD 当前一帧的全部数据快照。"""
    now = time.monotonic() if now is None else now
    season = season or fishdata.season_of()
    w_raw = weather if weather is not None else world.today_weather()
    theme = weather_theme(season, w_raw)

    pomo = app.pomo
    col = app.collection
    spot_key = app._current_spot()
    season_mode = prefs.get("season_mode", "real")
    if season_mode not in fishdata.SEASONS:
        season_mode = "real"
    real_season_zh = fishdata.SEASON_ZH.get(fishdata.real_season(), "春")
    by_spot, total_new = uncaught_now(app, season=season, game_time=game_time, weather=w_raw)
    spot_new = len(by_spot.get(spot_key, []))
    other_spot_new = sum(len(v) for k, v in by_spot.items() if k != spot_key)
    if spot_new > 0:
        theme = dict(theme, note="此刻这里有 %d 种新鱼出没" % spot_new)
    elif total_new > 0:
        theme = dict(theme, note="别的钓点有 %d 种新鱼出没" % total_new)
    elif season == "winter":
        theme = dict(theme, note="冬季不售种子，点右上角可换季")

    f_stat = farm_status(app)
    s_stat = shop_status(app)

    total_fish = len(app.album.fish) if getattr(app, "album", None) else len(getattr(app, "fish_list", []))
    caught_species = col.caught_species()
    today_caught = col.today_stats()["caught"]
    focus_min, break_min = MM.durations()

    rem = pomo.remaining(now) if pomo.phase != pomodoro.IDLE else 0.0
    total_sec = _phase_total(pomo)
    progress = 0.0 if pomo.phase == pomodoro.IDLE else max(0.0, min(1.0, 1.0 - rem / total_sec))

    # 快捷入口格（自动 1~3 格等宽排布）
    album_detail = ("此刻有 %d 种未收录的鱼出没" % total_new
                    if total_new > 0 else "已收录 %d / %d 种鱼" % (caught_species, total_fish))
    tiles = [{
        "id": "album",
        "title": "收藏图鉴",
        "sub": "%d/%d" % (caught_species, total_fish) if total_fish else "0",
        "badge": total_new > 0,
        "detail": album_detail,
        "action": "show_album",
        "icon_kind": "fish",
        "icon_id": "145",
    }]
    if f_stat["enabled"]:
        tiles.append({
            "id": "farm",
            "title": "我的农田",
            "sub": f_stat["short"],
            "badge": f_stat["badge"],
            "detail": f_stat["detail"],
            "action": "show_farm",
            "icon_kind": "crop" if f_stat["harvest_id"] else "dirt",
            "icon_id": f_stat["harvest_id"],
        })
    if s_stat["revealed"]:
        tiles.append({
            "id": "shop",
            "title": "小镇商店",
            "sub": s_stat["short"],
            "badge": s_stat["badge"],
            "detail": s_stat["detail"],
            "action": "show_shop",
            "icon_kind": "rod",
            "icon_id": s_stat["rod"],
        })

    # 钓点列表（供 spots 子页用）
    spot_rows = []
    shown_lock = False
    for key in world.SPOT_KEYS:
        if world.is_unlocked(key, caught_species):
            n_new = len(by_spot.get(key, []))
            spot_rows.append({
                "key": key,
                "name": world.spot_name(key),
                "unlocked": True,
                "selected": key == spot_key,
                "new_count": n_new,
            })
        elif not shown_lock:
            shown_lock = True
            need = max(1, world.unlock_need(key) - caught_species)
            spot_rows.append({
                "key": key,
                "name": world.spot_name(key),
                "unlocked": False,
                "selected": False,
                "need": need,
                "new_count": 0,
            })

    # 专注副标（轻巧带出当前作物）
    if pomo.phase == pomodoro.FOCUS:
        if pomo.paused:
            phase_sub = "第 %d 个番茄 · 已暂停" % (pomo.round + 1)
        elif f_stat["enabled"] and f_stat["growing"] > 0:
            phase_sub = "第 %d 个番茄 · 作物生长中" % (pomo.round + 1)
        else:
            phase_sub = "第 %d 个番茄 · 专注中" % (pomo.round + 1)
    elif pomo.fishing:
        if pomo.paused:
            phase_sub = "垂钓已暂停"
        elif app.boss_hidden:
            phase_sub = "水面已藏起 · %s 唤回" % app.BOSS_KEY_LABEL
        else:
            phase_sub = "悠闲垂钓中 · %s" % world.spot_name(spot_key)
    else:
        phase_sub = ""

    # 老板键授权状态（收进偏好设置，不再霸占主菜单）
    trusted = getattr(app, "_boss_key_trusted", lambda: None)()

    return {
        "page": page,
        "theme": theme,
        "phase": pomo.phase,
        "paused": pomo.paused,
        "fishing": pomo.fishing,
        "free_fishing": pomo.free_fishing,
        "clock": _clock(rem),
        "progress": progress,
        "phase_sub": phase_sub,
        "round": pomo.round,
        "durations": (focus_min, break_min),
        "gold": col.gold,
        "gold_text": "%sg" % format(col.gold, ","),
        "today_caught": today_caught,
        "spot_key": spot_key,
        "spot_name": world.spot_name(spot_key),
        "spot_new": spot_new,
        "other_spot_new": other_spot_new,
        "total_new": total_new,
        "season_mode": season_mode,
        "real_season_zh": real_season_zh,
        "boss_visible": app.session.state != S.HIDDEN,
        "boss_hidden": bool(app.boss_hidden and pomo.fishing),
        "boss_key_label": app.BOSS_KEY_LABEL,
        "boss_trusted": trusted,
        "tiles": tiles,
        "spots": spot_rows,
        "bobber_count": getattr(app.session, "bobber_count", 1),
        "bobber_total": getattr(app, "bobber_total", 0),
        "bobber_pref": getattr(app.session, "bobber_pref", 0),
        "mode": prefs.get("mode", MM.DEFAULT_MODE),
        "pond_width": app.pond.width_mode,
        "pond_height": app.pond.height,
        "pond_alpha": app.pond.alpha,
        "farm_on": app._farm_on(),
        "farm_desktop": app._farm_desktop_on(),
        "farm_top": app._farm_top(),
        "sound_on": app._sound_on(),
        "mono_icon": bool(prefs.get("menu_icon_mono", False)),
        "auto_sell": bool(prefs.get("auto_sell", False)),
        "auto_harvest": bool(prefs.get("auto_harvest", False)),
        "shipping_count": s_stat["ship_count"],
        "shipping_gold": s_stat["ship_gold"],
    }
