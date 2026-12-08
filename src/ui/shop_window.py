# -*- coding: utf-8 -*-
"""小镇商店：威利钓具店（鱼竿、鱼饵、浮漂配件）+ 皮埃尔杂货店（当季种子、农田扩建）+ 出货箱（卖出渔获、作物与宝石）。

与收藏图鉴保持 100% 一致的视觉结构：原版大木框 + 左侧竖排图标标签切换类目。
"""
import time

import objc
from Cocoa import NSApplication, NSMakeRect, NSTrackingArea, NSView

from .. import farm as farmlib
from .. import fishdata
from .. import gear as gearlib
from .. import progression
from ..gamecontent import fish_icon_path, junk_icon_path, ui_path
from . import common as C
from . import motion as M
from .shop_model import (EXPAND_DESC, EXPAND_NAME, MAC_PAGES, SEED_HINT, SHIP_EMPTY, SHIP_HINT,
                         WINTER_NOTE, expand_button, seed_desc, title as page_title)

TRACKING = 0x01 | 0x02 | 0x80 | 0x200

BOX_X, BOX_Y = 76, 8
BOX_W = 600
ROW_H = 56
HEAD_H = 92
ITEMS = [("rod", "bamboo"), ("rod", "fiberglass"), ("rod", "iridium"), ("bait", "bait")] + \
        [("tackle", k) for k in ("686", "694", "695", "693")]
BOX_H = HEAD_H + ROW_H * len(ITEMS) + 30
WIN_W, WIN_H = BOX_X + BOX_W + 12, BOX_H + 16
TAB_X, TAB_Y0, TAB_SIZE, TAB_STEP = 14, 52, 64, 74
BTN_W, BTN_H = 132, 34
SHIP_PER_PAGE = 7

W, H = WIN_W, WIN_H

ROD_DESC = {"bamboo": "最初的鱼竿。不能挂鱼饵。",
            "fiberglass": "能挂鱼饵：等鱼咬钩的时间减半。",
            "iridium": "能挂鱼饵，还能装 1 个浮漂配件。"}
LABEL = {"buy": "买", "poor": "钱不够", "locked": "", "owned": "装上", "equipped": "正在用"}
_SEASON_SEED_ICON = {"spring": "472", "summer": "479", "fall": "490", "winter": "472"}
_KIND_ORDER = {"mineral": 0, "fish": 1, "crop": 2}


class ShopView(NSView):

    def initWithFrame_(self, frame):
        self = objc.super(ShopView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.collection = None
        self.name_of = lambda i: str(i)
        self.fish_names = {}
        self.on_change = None
        self.flash = ""
        self.page = "gear"
        self.ship_page = 0
        self.season = fishdata.season_of
        self.hits = []
        self.hover_hit = None
        self.pressed_hit = None
        self.close_rect = None
        self.receipt = None               # 8A：全部出货后原地展示的星露谷每日收益结算小票
        self.receipt_tw = M.Tween(0.0)    # 合计入账滚动数字
        self.tab_tweens = {k: M.Tween(8.0 if k == "gear" else 0.0) for k, _ in MAC_PAGES}
        self.gold_tw = M.Tween(0.0)
        self.gold_inited = False
        self.gold_pulse = M.Pulse(0.28)
        self.textbox = C.image(ui_path("textbox"))
        self.tab_img = C.image(ui_path("tab_side")) or C.image(ui_path("tab"))
        self.star2 = C.image(ui_path("star_2"))
        self.stars = [None] + [C.image(ui_path("star_%d" % q)) for q in (1, 2, 3)]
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

    def acceptsFirstMouse_(self, event):
        return True

    def acceptsFirstResponder(self):
        return True

    def keyDown_(self, event):
        if self.receipt is not None:
            try:
                if event.keyCode() in (36, 53, 76):   # 回车 / Esc 收起结算小票
                    self.receipt = None
                    self.setNeedsDisplay_(True)
                    return
            except Exception:
                pass
        if C.is_close_key(event):
            C.close_window(self)

    @objc.python_method
    def gear(self):
        return gearlib.Gear(self.collection.gear)

    @objc.python_method
    def _shipping_sorted(self):
        rows = list(getattr(self.collection, "shipping", []) or [])
        rows.sort(key=lambda e: (-(e["count"] * e["price"]), _KIND_ORDER.get(e["kind"], 9),
                                 -e["quality"], e["id"]))
        return rows

    @objc.python_method
    def _find_hit(self, p):
        for target, (x, y, w, h) in self.hits:
            if x <= p.x <= x + w and y <= p.y <= y + h:
                return target
        return None

    def mouseMoved_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        h = self._find_hit(p)
        if h != self.hover_hit:
            self.hover_hit = h
            self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        if self.hover_hit is not None or self.pressed_hit is not None:
            self.hover_hit = None
            self.pressed_hit = None
            self.setNeedsDisplay_(True)

    def mouseDown_(self, event):
        p = self.convertPoint_fromView_(event.locationInWindow(), None)
        if C.in_rect(p, self.close_rect):
            C.close_window(self)
            return
        hit = self._find_hit(p)
        if hit is not None:
            self.pressed_hit = hit
            self._act(*hit)
            self.pressed_hit = None
            self.setNeedsDisplay_(True)
            return
        C.drag_window(self, event)

    def mouseUp_(self, event):
        if self.pressed_hit is not None:
            self.pressed_hit = None
            self.setNeedsDisplay_(True)

    @objc.python_method
    def _sync_anim(self, now):
        for k, tw in self.tab_tweens.items():
            target = 8.0 if k == self.page else 0.0
            if abs(tw.target - target) > 0.1:
                tw.to(target, now, M.DUR_MICRO)
        if self.collection is not None:
            g = float(self.collection.gold)
            if not self.gold_inited:
                self.gold_tw.snap(g)
                self.gold_inited = True
            elif abs(self.gold_tw.target - g) >= 1.0:
                if g > self.gold_tw.target:
                    self.gold_pulse.fire(now)
                self.gold_tw.to(g, now, M.DUR_NUM)

    @objc.python_method
    def tick(self, now):
        self._sync_anim(now)
        if (any(tw.active(now) for tw in self.tab_tweens.values())
                or self.gold_tw.active(now) or self.gold_pulse.active(now)
                or self.receipt_tw.active(now)):
            self.setNeedsDisplay_(True)

    @objc.python_method
    def _act(self, kind, key):
        col = self.collection
        if kind == "receipt_ok":
            self.receipt = None
            return
        if kind == "page":
            self.page, self.flash, self.receipt = key, "", None
            if key == "ship":
                self.ship_page = 0
            return
        if kind == "ship_arrow":
            rows = self._shipping_sorted()
            pages = max(1, (len(rows) + SHIP_PER_PAGE - 1) // SHIP_PER_PAGE)
            self.ship_page = max(0, min(pages - 1, self.ship_page + int(key)))
            return
        if kind == "sell_all":
            # 先按三类汇总构成星露谷每日收益结算小票，再执行清箱入账
            summary = {"fish": [0, 0], "crop": [0, 0], "mineral": [0, 0]}
            for e in (getattr(col, "shipping", []) or []):
                k = e.get("kind", "mineral")
                if k not in summary:
                    k = "mineral"
                c_n = int(e.get("count", 0))
                summary[k][0] += c_n
                summary[k][1] += c_n * int(e.get("price", 0))
            cnt, earned = col.sell_all_shipping()
            if cnt > 0:
                self.ship_page = 0
                self.flash = "全部出货 %d 件，入账 +%sg！" % (cnt, format(earned, ","))
                self.receipt = {
                    "fish": tuple(summary["fish"]),
                    "crop": tuple(summary["crop"]),
                    "mineral": tuple(summary["mineral"]),
                    "count": cnt,
                    "total": earned,
                }
                now = time.monotonic()
                self.receipt_tw.snap(0.0)
                self.receipt_tw.to(float(earned), now, M.DUR_NUM)
                C.play("Glass")
                if self.on_change:
                    self.on_change()
            return
        if kind == "sell_one":
            ekind, eid, eq = key
            cnt, earned = col.sell_shipping_item(ekind, eid, eq)
            if cnt > 0:
                self.flash = "卖出 %s ×%d，入账 +%sg" % (
                    self._ship_name(ekind, eid), cnt, format(earned, ","))
                C.play("Glass")
                if self.on_change:
                    self.on_change()
            return
        if kind == "expand":
            if farmlib.expand(col):
                self.flash = "农田扩建好了：现在有 6 块地"
                if self.on_change:
                    self.on_change()
            return
        if kind == "seed":
            if farmlib.buy_seed(col, key):
                self.flash = "买好了：%s（手上 %d 包）" % (self.name_of(key), col.count(key))
                if self.on_change:
                    self.on_change()
            return
        g = self.gear()
        state, _ = g.shop_state(key, col.level, col.gold)
        if state == "buy":
            g.buy(key, col)
            self.flash = "买好了：%s" % self._name(kind, key)
        elif state == "owned":
            if kind == "rod":
                g.equip_rod(key)
            else:
                g.equip_tackle(key)
            col.save()
            self.flash = "换上了：%s" % self._name(kind, key)
        elif state == "equipped" and kind == "tackle":
            g.equip_tackle(key)
            col.save()
            self.flash = "卸下了：%s" % self._name(kind, key)
        else:
            return
        if self.on_change:
            self.on_change()

    @objc.python_method
    def _name(self, kind, key):
        if kind == "rod":
            return gearlib.rod_name(key)
        if kind == "bait":
            return self.name_of("685")
        return self.name_of(key)

    @objc.python_method
    def _ship_name(self, kind, item_id):
        if kind == "fish":
            return self.fish_names.get(str(item_id)) or self.name_of(item_id)
        return self.name_of(item_id)

    @objc.python_method
    def _draw_tabs(self, g, has_ship, now):
        """左侧竖排图标标签（与收藏图鉴一致的 90ms 平滑滑出/收回动效与视觉重心居中）。"""
        for i, (key, _label) in enumerate(MAC_PAGES):
            active = key == self.page
            off = self.tab_tweens[key].value(now)
            x = round(TAB_X + off)
            y = TAB_Y0 + i * TAB_STEP
            if self.tab_img is not None:
                C.draw(self.tab_img, x, y, TAB_SIZE, TAB_SIZE)
            else:
                C.stardew_box(NSMakeRect(x, y, TAB_SIZE, TAB_SIZE), step=3)
            if key == "gear":
                icon_path = ui_path("rod_" + (g.rod or "bamboo"))
            elif key == "seeds":
                seed_id = _SEASON_SEED_ICON.get(self.season(), "472")
                icon_path = junk_icon_path(seed_id)
            else:
                sbin = ui_path("shipping_bin")
                chest = ui_path("chest")
                icon_path = (sbin if C.image(sbin) is not None
                             else (chest if C.image(chest) is not None else junk_icon_path("72")))
            vis_w = round(50.0 - off)
            C.draw_centered_icon(icon_path, x + 10, y + 8, vis_w, 48, max_size=34.0)
            if key == "ship" and has_ship:
                if self.star2 is not None:
                    C.draw(self.star2, x + 4, y + 4, 15, 15)
                else:
                    C.fill_star(x + 11, y + 11, 7, (248, 200, 36))
            self.hits.append((("page", key), (x, y, TAB_SIZE, TAB_SIZE)))

    @objc.python_method
    def _draw_tab_tip(self):
        """悬停左侧图标标签时，在右侧紧贴弹出小巧的原版木框名称牌。"""
        if not self.hover_hit or self.hover_hit[0] != "page":
            return
        key = self.hover_hit[1]
        names = {"gear": "威利钓具店", "seeds": "皮埃尔种子", "ship": "出货箱"}
        txt = names.get(key)
        if not txt:
            return
        idx = next((i for i, (k, _) in enumerate(MAC_PAGES) if k == key), 0)
        attrs = C.text_attrs(11.5, C.C_TEXT, bold=True, align="center")
        tw = max(62, int(C.text_size(txt, attrs).width + 24))
        tx = BOX_X + 6
        ty = TAB_Y0 + idx * TAB_STEP + 16
        C.draw_box9(self.textbox, tx, ty, tw, 28, scale=1.5, fallback_step=2)
        C.draw_text(txt, tx, ty + 6, tw, 16, attrs)

    def drawRect_(self, rect):
        C.pixel_mode()
        col = self.collection
        if col is None:
            return
        now = time.monotonic()
        self._sync_anim(now)
        g = self.gear()
        ship_cnt, ship_val = col.shipping_total()
        self.hits = []
        self._draw_tabs(g, ship_cnt > 0, now)
        C.draw_box9(self.textbox, BOX_X, BOX_Y, BOX_W, BOX_H, scale=4)

        x0 = BOX_X + 32
        y0 = BOX_Y
        shown_gold = int(round(self.gold_tw.value(now)))
        C.draw_text(page_title(self.page), x0, y0 + 24, 380, 26, C.text_attrs(19, C.C_TEXT, bold=True))
        if self.page == "ship":
            sub = ("金币 %sg · 待出货 %d 件（共 %sg）"
                   % (format(shown_gold, ","), ship_cnt, format(ship_val, ","))
                   if ship_cnt > 0 else "金币 %sg · 出货箱空空如也" % format(shown_gold, ","))
        else:
            sub = "金币 %sg · 钓鱼等级 %d · 鱼饵 %d" % (format(shown_gold, ","), col.level, col.count("685"))
        glow = self.gold_pulse.level(now)
        sub_rgb = (158, 86, 8) if glow > 0.15 else C.C_TEXT
        C.draw_text(sub, x0, y0 + 56, BOX_W - 64, 18, C.text_attrs(12.5, sub_rgb, bold=glow > 0.15))
        self.close_rect = C.draw_close(BOX_X + BOX_W - C.CLOSE_SIZE - 16, y0 + 16)
        if self.flash:
            C.draw_text(self.flash, BOX_X + BOX_W - 330, y0 + 58, 290, 18,
                        C.text_attrs(12, (40, 120, 30), bold=True, align="right"))
        y = y0 + HEAD_H
        if self.page == "ship":
            self._draw_shipping(y, y0, ship_cnt, ship_val, now)
            self._draw_tab_tip()
            return
        if self.page == "seeds":
            C.fill_rect(BOX_X + 28, y, BOX_W - 56, 1, C.C_EDGE_INNER)
            self._expand_row(y + 6)
            y += ROW_H
            seeds = farmlib.seeds_for_sale(self.season())
            if not seeds:
                C.draw_text(WINTER_NOTE, BOX_X + 36, y + 20, BOX_W - 72, 40,
                            C.text_attrs(13, C.C_TEXT))
            for seed in seeds:
                C.fill_rect(BOX_X + 28, y, BOX_W - 56, 1, C.C_EDGE_INNER)
                self._seed_row(seed, y + 6)
                y += ROW_H
            C.draw_text(SEED_HINT,
                        BOX_X + 36, y0 + BOX_H - 40, BOX_W - 72, 18, C.text_attrs(11.5, C.C_EDGE_MID))
            self._draw_tab_tip()
            return
        for kind, key in ITEMS:
            C.fill_rect(BOX_X + 28, y, BOX_W - 56, 1, C.C_EDGE_INNER)
            self._row(g, kind, key, y + 6)
            y += ROW_H
        self._draw_tab_tip()

    # MARK: 出货箱页面与每日收益结算小票

    @objc.python_method
    def _draw_shipping(self, y, y0, ship_cnt, ship_val, now):
        if self.receipt is not None:
            self._draw_receipt(y, y0, now)
            return
        rows = self._shipping_sorted()
        C.fill_rect(BOX_X + 28, y, BOX_W - 56, 1, C.C_EDGE_INNER)
        if not rows:
            sbin = ui_path("shipping_bin")
            empty_icon = sbin if C.image(sbin) is not None else ui_path("chest")
            C.draw_centered_icon(empty_icon, BOX_X + (BOX_W - 64) / 2.0, y + 72, 64, 64, max_size=56.0)
            C.draw_text(SHIP_EMPTY, BOX_X + 70, y + 150, BOX_W - 140, 56,
                        C.text_attrs(13, C.C_EDGE_MID, align="center"))
            C.draw_text(SHIP_HINT, BOX_X + 36, y0 + BOX_H - 40, BOX_W - 72, 18,
                        C.text_attrs(11.5, C.C_EDGE_MID))
            return

        pages = max(1, (len(rows) + SHIP_PER_PAGE - 1) // SHIP_PER_PAGE)
        self.ship_page = max(0, min(pages - 1, self.ship_page))
        shown = rows[self.ship_page * SHIP_PER_PAGE:(self.ship_page + 1) * SHIP_PER_PAGE]
        for entry in shown:
            self._ship_row(entry, y + 6)
            y += ROW_H
            C.fill_rect(BOX_X + 28, y, BOX_W - 56, 1, C.C_EDGE_INNER)

        # 底部操作栏：左翻页 / 提示，右醒目「全部出货 · +Xg」大按钮
        bar_y = y0 + BOX_H - 64
        if pages > 1:
            ax = BOX_X + 36
            if self.ship_page > 0:
                if self.arrows[0] is not None:
                    C.draw(self.arrows[0], ax, bar_y + 7, 28, 25)
                else:
                    C.draw_text("◀", ax, bar_y + 8, 28, 24, C.text_attrs(16, C.C_TEXT, align="center"))
                self.hits.append((("ship_arrow", -1), (ax, bar_y + 4, 32, 32)))
            C.draw_text("%d / %d" % (self.ship_page + 1, pages), ax + 36, bar_y + 11, 56, 18,
                        C.text_attrs(12, C.C_EDGE_MID, align="center"))
            if self.ship_page < pages - 1:
                rx = ax + 96
                if self.arrows[1] is not None:
                    C.draw(self.arrows[1], rx, bar_y + 7, 28, 25)
                else:
                    C.draw_text("▶", rx, bar_y + 8, 28, 24, C.text_attrs(16, C.C_TEXT, align="center"))
                self.hits.append((("ship_arrow", 1), (rx, bar_y + 4, 32, 32)))
        else:
            C.draw_text(SHIP_HINT, BOX_X + 36, bar_y + 13, 330, 18, C.text_attrs(11.0, C.C_EDGE_MID))

        all_w, all_h = 196, 40
        all_x = BOX_X + BOX_W - 36 - all_w
        C.draw_box9(self.textbox, all_x, bar_y, all_w, all_h, scale=2, fallback_step=2)
        C.fill_rect(all_x + 6, bar_y + 6, all_w - 12, all_h - 12, (255, 240, 190), 0.45)
        C.fill_rect(all_x + 12, bar_y + all_h - 8, all_w - 24, 2, C.C_EDGE_GOLD)
        C.draw_fit("全部出货 · +%sg" % format(ship_val, ","), all_x + 10, bar_y + 11, all_w - 20,
                   13, C.C_TEXT, bold=True, align="center")
        self.hits.append((("sell_all", None), (all_x, bar_y, all_w, all_h)))

    @objc.python_method
    def _draw_receipt(self, y, y0, now):
        """8A：星露谷经典每日收益结算小票（原地展示，不弹新窗口）。"""
        rec = self.receipt
        C.fill_rect(BOX_X + 28, y, BOX_W - 56, 1, C.C_EDGE_INNER)
        cw = 420
        cx = BOX_X + (BOX_W - cw) / 2.0
        cy = y + 18
        C.draw_text("今日出货结算", cx, cy, cw, 24, C.text_attrs(17, C.C_TEXT, bold=True, align="center"))
        C.draw_text("鹈鹕镇海港 · 路易斯已清点收箱（共 %d 件）" % rec["count"],
                    cx, cy + 26, cw, 18, C.text_attrs(11.5, C.C_EDGE_MID, align="center"))
        ry = cy + 56
        cat_defs = [
            ("fish", "垂钓渔获", "条", fish_icon_path("136")),
            ("crop", "农田收成", "份", junk_icon_path("254")),
            ("mineral", "宝箱矿石", "件", junk_icon_path("72")),
        ]
        for k, title, unit, ipath in cat_defs:
            cnt, amt = rec[k]
            C.fill_rect(cx, ry, cw, 44, (252, 234, 194))
            C.draw_centered_icon(ipath, cx + 10, ry + 6, 32, 32, max_size=28.0)
            lbl = "%s（%d %s）" % (title, cnt, unit) if cnt > 0 else "%s（无）" % title
            C.draw_text(lbl, cx + 52, ry + 13, 210, 18,
                        C.text_attrs(13, C.C_TEXT if cnt > 0 else C.C_EDGE_MID, bold=cnt > 0))
            val_txt = "+%sg" % format(amt, ",") if amt > 0 else "0g"
            C.draw_text(val_txt, cx + cw - 136, ry + 13, 120, 18,
                        C.text_attrs(13.5, (158, 78, 8) if amt > 0 else C.C_EDGE_MID,
                                     bold=amt > 0, align="right"))
            ry += 52

        C.fill_rect(cx, ry + 2, cw, 2, C.C_EDGE_GOLD)
        shown_total = int(round(self.receipt_tw.value(now)))
        C.draw_text("合计入账", cx + 6, ry + 14, 140, 22, C.text_attrs(15, C.C_TEXT, bold=True))
        C.draw_text("+%sg" % format(shown_total, ","), cx + cw - 180, ry + 11, 174, 26,
                    C.text_attrs(18.5, (176, 86, 6), bold=True, align="right"))

        bw, bh = 160, 38
        bx = BOX_X + (BOX_W - bw) / 2.0
        by = y0 + BOX_H - 64
        hov = self.hover_hit == ("receipt_ok", None)
        C.draw_box9(self.textbox, bx, by, bw, bh, scale=2, fallback_step=2)
        if hov:
            C.fill_rect(bx + 6, by + 6, bw - 12, bh - 12, (255, 240, 190), 0.5)
        C.fill_rect(bx + 12, by + bh - 8, bw - 24, 2, C.C_EDGE_GOLD)
        C.draw_text("收下金币", bx, by + 10, bw, 18, C.text_attrs(13.5, C.C_TEXT, bold=True, align="center"))
        self.hits.append((("receipt_ok", None), (bx, by, bw, bh)))

    @objc.python_method
    def _ship_row(self, entry, y):
        ekind, eid, eq = entry["kind"], entry["id"], entry["quality"]
        cnt, price = entry["count"], entry["price"]
        subtotal = cnt * price
        icon_path = fish_icon_path(eid) if ekind == "fish" else junk_icon_path(eid)
        C.draw_centered_icon(icon_path, BOX_X + 36, y + 2, 40, 40, max_size=36.0)
        if eq > 0:
            star = self.stars[min(3, eq)]
            if star is not None:
                C.draw(star, BOX_X + 32, y + 24, 18, 18)
            else:
                C.fill_star(BOX_X + 40, y + 33, 7, progression.QUALITY_COLORS[min(3, eq)])

        name = self._ship_name(ekind, eid)
        if eq > 0:
            name += " · %s" % progression.QUALITY_NAMES[min(3, eq)]
        kind_tag = {"fish": "渔获", "crop": "作物", "mineral": "宝物"}.get(ekind, "")
        C.draw_text(name, BOX_X + 90, y + 2, 300, 20, C.text_attrs(14, C.C_TEXT, bold=True))
        desc = "%s · 数量 ×%d · 单价 %dg" % (kind_tag, cnt, price)
        C.draw_fit(desc, BOX_X + 90, y + 24, 340, 11.5, C.C_EDGE_MID, align=None)

        bx = BOX_X + BOX_W - 36 - BTN_W
        C.draw_box9(self.textbox, bx, y + 4, BTN_W, BTN_H, scale=2, fallback_step=2)
        C.draw_fit("卖出 · +%dg" % subtotal, bx + 6, y + 12, BTN_W - 12, 12, C.C_TEXT, True, "center")
        self.hits.append((("sell_one", (ekind, eid, eq)), (bx, y + 4, BTN_W, BTN_H)))

    # MARK: 钓具与种子行

    @objc.python_method
    def _expand_row(self, y):
        C.draw(C.image(ui_path("dirt2_tm")), BOX_X + 38, y + 4, 36, 36)
        C.draw_text(EXPAND_NAME, BOX_X + 90, y + 2, 300, 20, C.text_attrs(14, C.C_TEXT, bold=True))
        C.draw_fit(EXPAND_DESC % farmlib.EXPAND_LEVEL, BOX_X + 90, y + 24, 340, 11.5, C.C_EDGE_MID, align=None)
        label, ok = expand_button(self.collection)
        bx = BOX_X + BOX_W - 36 - BTN_W
        if ok:
            C.draw_box9(self.textbox, bx, y + 4, BTN_W, BTN_H, scale=2, fallback_step=2)
            self.hits.append((("expand", "farm"), (bx, y + 4, BTN_W, BTN_H)))
        C.draw_text(label, bx, y + 12, BTN_W, 18,
                    C.text_attrs(12, C.C_TEXT if ok else (150, 110, 90), bold=True, align="center"))

    @objc.python_method
    def _seed_row(self, seed, y):
        col = self.collection
        C.draw_centered_icon(junk_icon_path(seed), BOX_X + 36, y + 2, 40, 40, max_size=38.0)
        C.draw_text(self.name_of(seed), BOX_X + 90, y + 2, 300, 20, C.text_attrs(14, C.C_TEXT, bold=True))
        C.draw_fit(seed_desc(seed, col), BOX_X + 90, y + 24, 340, 11.5, C.C_EDGE_MID, align=None)
        price = farmlib.SEED_PRICES[seed]
        bx = BOX_X + BOX_W - 36 - BTN_W
        ok = col.gold >= price
        if ok:
            C.draw_box9(self.textbox, bx, y + 4, BTN_W, BTN_H, scale=2, fallback_step=2)
            self.hits.append((("seed", seed), (bx, y + 4, BTN_W, BTN_H)))
        C.draw_text("%s · %dg" % ("买一包" if ok else "钱不够", price), bx, y + 12, BTN_W, 18,
                    C.text_attrs(12, C.C_TEXT if ok else (150, 110, 90), bold=True, align="center"))

    @objc.python_method
    def _row(self, g, kind, key, y):
        col = self.collection
        if kind == "rod":
            icon_path, desc = ui_path("rod_" + key), ROD_DESC[key]
        elif kind == "bait":
            icon_path, desc = junk_icon_path("685"), "等鱼咬钩的时间减半（抛竿时自动挂上）。"
        else:
            icon_path, desc = junk_icon_path(key), gearlib.TACKLE[key][2] + "。只有铱金钓竿能装。"
        C.draw_centered_icon(icon_path, BOX_X + 36, y + 2, 40, 40, max_size=38.0)
        C.draw_text(self._name(kind, key), BOX_X + 90, y + 2, 300, 20, C.text_attrs(14, C.C_TEXT, bold=True))
        C.draw_fit(desc, BOX_X + 90, y + 24, 340, 11.5, C.C_EDGE_MID, align=None)
        state, note = g.shop_state(key, col.level, col.gold)
        bx = BOX_X + BOX_W - 36 - BTN_W
        label = LABEL[state]
        if state in ("buy", "poor"):
            label = "%s · %s" % (label, note)
        elif state == "locked":
            label = note
        if state in ("buy", "owned") or (state == "equipped" and kind == "tackle"):
            C.draw_box9(self.textbox, bx, y + 4, BTN_W, BTN_H, scale=2, fallback_step=2)
            self.hits.append(((kind, key), (bx, y + 4, BTN_W, BTN_H)))
        if state == "equipped":
            label = "正在用" + ("（再点卸下）" if kind == "tackle" else "")
        color = C.C_TEXT if state in ("buy", "owned", "equipped") else (150, 110, 90)
        C.draw_fit(label, bx + 6, y + 12, BTN_W - 12, 12, color, True, "center")


class ShopWindow(object):

    def __init__(self, collection, name_of, on_change=None, fish_list=None):
        self.collection = collection
        self.name_of = name_of
        self.fish_names = {f.id: f.display_name for f in (fish_list or [])}
        self.on_change = on_change
        self.window = None
        self.view = None

    def _create(self):
        win = C.game_window(WIN_W, WIN_H, "小镇商店")
        self.view = ShopView.alloc().initWithFrame_(NSMakeRect(0, 0, WIN_W, WIN_H))
        self.view.collection = self.collection
        self.view.name_of = self.name_of
        self.view.fish_names = self.fish_names
        self.view.on_change = self.on_change
        win.setContentView_(self.view)
        win.center()
        self.window = win

    def show(self, page=None):
        if self.window is None:
            self._create()
        self.view.flash = ""
        if page:
            self.view.page = page
            if page == "ship":
                self.view.ship_page = 0
        self.view.setNeedsDisplay_(True)
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        self.window.makeKeyAndOrderFront_(None)
        self.window.makeFirstResponder_(self.view)

    def refresh(self):
        if self.view is not None:
            self.view.setNeedsDisplay_(True)

    def update(self, now):
        if self.window is not None and self.window.isVisible() and self.view is not None:
            self.view.tick(now)
