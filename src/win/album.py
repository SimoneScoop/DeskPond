# -*- coding: utf-8 -*-
"""Windows 版收藏图鉴：与 Mac 版一致的原版「收藏」菜单样式（数据部分共用 ui/album_model.py）。"""
from .. import farm as farmlib
from .. import fishdata, progression, world
from ..gamecontent import fish_icon_path, junk_icon_path, ui_path
from ..ui.album_model import FISH_FILTERS, PAGES, Album, Bobber, milestone_names
from . import qtdraw as C
from .base import GameWindow

WIN_W, WIN_H = 830, 556
BOX_X, BOX_Y, BOX_W, BOX_H = 88, 10, 732, 536
TAB_X, TAB_Y0, TAB_SIZE, TAB_STEP = 26, 54, 64, 74
COLS, ROWS, CELL, ICON = 10, 5, 64, 48
GRID_X, GRID_Y = BOX_X + 46, 148
ARROW_W, ARROW_H = 48, 44
ARROW_Y = BOX_Y + BOX_H - 58
FILTER_Y, FILTER_H = 98, 32
TIP_W = 300


class AlbumWidget(GameWindow):

    def __init__(self, album):
        super(AlbumWidget, self).__init__(WIN_W, WIN_H, "收藏图鉴")
        self.album = album
        self.entries = []
        self.now_ids = set()
        self.page_no = 0
        self.hover = None
        self.hover_tab = None
        self.selected = None
        self.hits = []
        self.textbox = C.ui("textbox")
        self.tab_img = C.ui("tab_side") or C.ui("tab")       # 开口朝右的竖排标签
        self.arrows = (C.ui("arrow_l"), C.ui("arrow_r"))
        self.stars = [None] + [C.ui("star_%d" % q) for q in (1, 2, 3)]

    # MARK: 交互

    def _hit(self, x, y):
        for kind, value, (hx, hy, w, h) in reversed(self.hits):
            if hx <= x <= hx + w and hy <= y <= hy + h:
                return kind, value
        return None, None

    def mouseMoveEvent(self, e):
        kind, value = self._hit(e.position().x(), e.position().y())
        hover = value if kind == "cell" else None
        hover_tab = value if kind == "page" else None
        if hover is not self.hover or hover_tab != self.hover_tab:
            self.hover = hover
            self.hover_tab = hover_tab
            self.update()

    def leaveEvent(self, e):
        if self.hover is not None or self.hover_tab is not None:
            self.hover = None
            self.hover_tab = None
            self.update()

    def on_click(self, x, y):
        kind, value = self._hit(x, y)
        a = self.album
        if kind == "page":
            a.page, self.page_no, self.selected = value, 0, None
        elif kind == "filter":
            a.filter, self.page_no, self.selected = value, 0, None
        elif kind == "arrow":
            self.page_no = max(0, min(self.pages() - 1, self.page_no + value))
        elif kind == "random" and a.on_bobber:
            a.on_bobber("random")
        elif kind == "cell":
            self.selected = value
            if isinstance(value, Bobber) and a.got(value) and a.on_bobber:
                a.on_bobber(value.index)
        else:
            return False
        self.reload()
        return True

    def reload(self):
        a = self.album
        self.entries = a.entries()
        self.now_ids = a.available_now() if a.page == "fish" else set()
        self.page_no = max(0, min(self.page_no, self.pages() - 1))
        self.update()

    def pages(self):
        per = COLS * ROWS
        return max(1, (len(self.entries) + per - 1) // per)

    # MARK: 绘制

    def paintEvent(self, e):
        a = self.album
        self.hits = []
        with C.painting(self):
            self._draw_tabs(a)
            C.draw_box9(self.textbox, BOX_X, BOX_Y, BOX_W, BOX_H, scale=4)
            self._draw_header(a)
            self.close_rect = C.draw_close(BOX_X + BOX_W - C.CLOSE_SIZE - 14, BOX_Y + 14)
            self._draw_grid(a)
            self._draw_arrows()
            tip = self.hover or self.selected
            if tip is not None:
                self._draw_tooltip(a, tip)
            self._draw_tab_tip()

    def _draw_tabs(self, a):
        """左边一列标签：原版空白标签 + 视觉重心居中的原版图标。"""
        chest = ui_path("chest")
        paths = {"fish": fish_icon_path("145"),
                 "items": chest if C.image(chest) is not None else junk_icon_path("168"),
                 "crops": junk_icon_path("24"),
                 "bobbers": ui_path("bobber_icon_0")}
        for i, (key, _title) in enumerate(PAGES):
            off = 8 if key == a.page else 0
            x = TAB_X + off
            y = TAB_Y0 + i * TAB_STEP
            if self.tab_img is not None:
                C.draw(self.tab_img, x, y, TAB_SIZE, TAB_SIZE)
            else:
                C.stardew_box(x, y, TAB_SIZE, TAB_SIZE, step=3)
            vis_w = 50 - off
            C.draw_centered_icon(paths.get(key), x + 10, y + 8, vis_w, 48, max_size=34.0)
            self.hits.append(("page", key, (x, y, TAB_SIZE, TAB_SIZE)))

    def _draw_tab_tip(self):
        if not self.hover_tab:
            return
        names = dict(PAGES)
        txt = names.get(self.hover_tab)
        if not txt:
            return
        idx = next((i for i, (k, _) in enumerate(PAGES) if k == self.hover_tab), 0)
        attrs = C.text_attrs(11.5, C.C_TEXT, bold=True, align="center")
        tw = max(62, int(C.text_size(txt, attrs).width + 24))
        tx = BOX_X + 6
        ty = TAB_Y0 + idx * TAB_STEP + 16
        C.draw_box9(self.textbox, tx, ty, tw, 28, scale=1.5, fallback_step=2)
        C.draw_text(txt, tx, ty + 6, tw, 16, attrs)

    def _draw_header(self, a):
        col = a.collection
        x0, w = BOX_X + 44, BOX_W - 88
        big = C.text_attrs(19, C.C_TEXT, bold=True)
        small = C.text_attrs(12, C.C_TEXT)
        title = dict(PAGES)[a.page]
        if a.page == "fish":
            title = "鱼  %d / %d" % (a.caught(), a.total)
        elif a.page == "bobbers":
            title = "浮漂  %d / %d" % (a.bobber_count(), a.bobber_total)
        C.draw_text(title, x0, 40, 300, 28, big)
        if a.page == "fish":
            lv, have, need = progression.level_progress(col.xp)
            week = col.week_stats()
            C.draw_text("钓鱼等级 %d" % lv, x0 + 252, 46, 90, 18, C.text_attrs(12.5, C.C_TEXT, True))
            bx, by, bw, bh = x0 + 340, 50, 120, 10
            C.fill_rect(bx, by, bw, bh, C.C_EDGE_MID)
            C.fill_rect(bx + 1, by + 1, (bw - 2) * (float(have) / need if need else 1), bh - 2,
                        (120, 200, 60))
            C.draw_text("本周 %d 条 · %sg" % (week["caught"], format(col.gold, ",")),
                        bx + bw + 10, 46, 150, 18, small)
            titles = milestone_names(a.caught(), a.total)
            if titles:
                tx = x0 + 252
                if self.stars[2] is not None:
                    C.draw(self.stars[2], tx, 67, 14, 14)
                else:
                    C.fill_star(tx + 7, 74, 6, (248, 200, 36))
                C.draw_text("、".join(titles), tx + 18, 66, 300, 18, small)
            fx = x0
            for key, label in FISH_FILTERS:
                fw = C.text_size(label, C.text_attrs(12.5, C.C_TEXT, True)).width + 34
                self._button(fx, FILTER_Y, fw, FILTER_H, label, key == a.filter)
                self.hits.append(("filter", key, (fx, FILTER_Y, fw, FILTER_H)))
                fx += fw + 8
        elif a.page == "bobbers":
            C.draw_text("和钓鱼店的浮漂机一样：每多钓到 2 种不同的鱼解锁一种。点一下换上。",
                        x0, 70, w, 18, small)
            rlbl = "随机（每次抛竿换一个）"
            rw = max(180, int(C.text_size(rlbl, C.text_attrs(12.5, C.C_TEXT, True)).width + 36))
            self._button(x0, FILTER_Y, rw, FILTER_H, rlbl, a.bobber_pref() == "random")
            self.hits.append(("random", None, (x0, FILTER_Y, rw, FILTER_H)))
        elif a.page == "crops":
            C.draw_text("每完成一个番茄，农田过一天；成熟后点作物亲手收获（也可切自动）。",
                        x0, 70, w, 18, small)
        else:
            C.draw_text("钓上来的杂物、宝箱里开出的东西。", x0, 70, w, 18, small)

    def _button(self, x, y, w, h, label, active):
        C.draw_box9(self.textbox, x, y, w, h, scale=2, fallback_step=2)
        if active:
            C.fill_rect(x + 5, y + 5, w - 10, h - 10, (255, 240, 190), 0.55)
            C.fill_rect(x + 12, y + h - 7, w - 24, 2, C.C_EDGE_GOLD)
        C.draw_text(label, x, y + (h - 17) / 2.0, w, 18,
                    C.text_attrs(12.5, C.C_TEXT if active else C.C_EDGE_MID, bold=active, align="center"))

    def _draw_grid(self, a):
        per = COLS * ROWS
        shown = self.entries[self.page_no * per:(self.page_no + 1) * per]
        if not shown:
            C.draw_text("这里还没有东西。换个筛选，或者换个时间、钓点再来。", GRID_X, GRID_Y + 8,
                        COLS * CELL, 20, C.text_attrs(12.5, C.C_TEXT))
        pref = a.bobber_pref()
        for i, e in enumerate(shown):
            x, y = GRID_X + (i % COLS) * CELL, GRID_Y + (i // COLS) * CELL
            off = (CELL - ICON) / 2.0
            got = a.got(e)
            if e is self.hover or e is self.selected:
                C.fill_rect(x + 4, y + 4, CELL - 8, CELL - 8, C.C_EDGE_INNER, 0.35)
            if isinstance(e, Bobber):
                name = "bobber_icon_%d%s" % (e.index, "" if got else "_s")
                if got and str(pref) == str(e.index):
                    C.draw_box9(self.textbox, x + 2, y + 2, CELL - 4, CELL - 4, scale=2,
                                fallback_step=2)
                C.draw(C.ui(name), x + off, y + off, ICON, ICON)
            elif isinstance(e, fishdata.Junk):
                C.draw(C.image(junk_icon_path(e.id, shadow=not got)), x + off, y + off, ICON, ICON)
            else:
                entry = a.collection.fish.get(e.id)
                C.draw(C.image(fish_icon_path(e.id, shadow=entry is None)), x + off, y + off,
                       ICON, ICON)
                q = (entry or {}).get("best_quality", 0)
                if q:
                    if self.stars[q] is not None:
                        C.draw(self.stars[q], x + off - 2, y + off + ICON - 18, 20, 20)
                    else:
                        C.fill_star(x + off + 8, y + off + ICON - 8, 7, progression.QUALITY_COLORS[q])
                if e.id in self.now_ids and a.filter != "now":
                    # 像素菱形绿星标（星露谷风格「此刻可钓」）
                    mx, my = x + CELL - 15, y + 7
                    C.fill_rect(mx + 3, my, 4, 10, (34, 92, 42))
                    C.fill_rect(mx, my + 3, 10, 4, (34, 92, 42))
                    C.fill_rect(mx + 3, my + 2, 4, 6, (94, 210, 96))
                    C.fill_rect(mx + 2, my + 3, 6, 4, (94, 210, 96))
                    C.fill_rect(mx + 4, my + 3, 2, 2, (226, 255, 224))
            self.hits.append(("cell", e, (x, y, CELL, CELL)))

    def _draw_arrows(self):
        n = self.pages()
        if n <= 1:
            return
        left, right = self.arrows
        if self.page_no > 0:
            self._arrow(left, BOX_X + 34, -1)
        if self.page_no < n - 1:
            self._arrow(right, BOX_X + BOX_W - 34 - ARROW_W, 1)
        C.draw_text("%d / %d" % (self.page_no + 1, n), BOX_X, ARROW_Y + 12, BOX_W, 18,
                    C.text_attrs(12.5, C.C_TEXT, bold=True, align="center"))

    def _arrow(self, img, x, step):
        if img is not None:
            C.draw(img, x, ARROW_Y, ARROW_W, ARROW_H)
        else:
            C.draw_text("◀" if step < 0 else "▶", x, ARROW_Y, ARROW_W, ARROW_H,
                        C.text_attrs(26, C.C_EDGE_GOLD, bold=True))
        self.hits.append(("arrow", step, (x, ARROW_Y, ARROW_W, ARROW_H)))

    def tip_lines(self, a, e):
        """说明框里的内容：(名字, 描述, [其余几行])。和 Mac 版一样。"""
        col = a.collection
        if isinstance(e, Bobber):
            if a.got(e):
                state = "正在用" if str(a.bobber_pref()) == str(e.index) else "点一下换上"
                return "浮漂 · 样式 %d" % (e.index + 1), None, [state]
            need = progression.species_for_style(e.index) - col.caught_species()
            return "？？？", None, ["再钓到 %d 种新鱼解锁" % max(1, need)]
        if isinstance(e, fishdata.Junk):
            if not a.got(e):
                return "？？？", None, ["还没种出来过" if e.id in farmlib.CROP_NAMES else "还没见过"]
            if e.id in col.crops:
                seed = [s for s, v in farmlib.CROPS.items() if v[1] == e.id]
                days = sum(farmlib.CROPS[seed[0]][3]) if seed else 0
                return e.display_name, None, ["种出来 %d 个" % col.crops[e.id],
                                              "从播种到成熟要 %d 个番茄" % days]
            if e.id in col.items:
                return e.display_name, None, ["钓上来 %d 个" % col.items[e.id]]
            return e.display_name, None, ["宝箱开出 %d 个 · 手上还有 %d 个" % (
                col.treasure.get(e.id, 0), col.count(e.id))]
        entry = col.fish.get(e.id)
        hint = fishdata.hint(e, [world.spot_name(k) for k in world.spots_of(e.id)])
        if entry is None:
            return "？？？", None, [hint]
        return e.display_name, e.desc, [
            "钓到 %d 条 · 最大 %d 英寸" % (entry["count"], entry["max_size"]),
            "最高品质：%s%s" % (progression.QUALITY_NAMES[entry.get("best_quality", 0)],
                              " · 完美 %d 次" % entry["perfect"] if entry.get("perfect") else ""),
            hint]

    def _draw_tooltip(self, a, e):
        name, desc, lines = self.tip_lines(a, e)
        tw = TIP_W - 40
        big = C.text_attrs(15, C.C_TEXT, True)
        body = C.text_attrs(11.5, C.C_TEXT)
        small = C.text_attrs(11.5, C.C_EDGE_MID)
        name_h = C.text_height(name, big, tw)
        desc_h = C.text_height(desc, body, tw) if desc else 0
        line_h = [C.text_height(line, small, tw) for line in lines]
        h = 18 + name_h + 10 + (desc_h + 12 if desc else 0) + sum(line_h) + 4 * len(lines) + 20
        cell = [r for kind, v, r in self.hits if kind == "cell" and v is e]
        if not cell:
            return
        cx, cy, _, _ = cell[0]
        x = cx + CELL + 6
        if x + TIP_W > WIN_W - 6:
            x = cx - TIP_W - 6
        y = max(6, min(WIN_H - h - 6, cy))
        C.draw_box9(self.textbox, x, y, TIP_W, h, scale=3)
        C.draw_text(name, x + 20, y + 18, tw, name_h + 4, big)
        ty = y + 18 + name_h + 10
        if desc:
            C.draw_text(desc, x + 20, ty, tw, desc_h + 4, body)
            ty += desc_h + 12
        for line, lh in zip(lines, line_h):
            C.draw_text(line, x + 20, ty, tw, lh + 4, small)
            ty += lh + 4


class AlbumWindow(object):
    """和 Mac 版 CollectionWindow 一样的接口。"""

    def __init__(self, fish_list, collection, items=None, spot_fn=None, weather_fn=None):
        self.album = Album(fish_list, collection, items, spot_fn, weather_fn)
        self.fish = self.album.all_fish
        self.collection = collection
        self.view = None

    @property
    def window(self):
        return self.view

    def set_page(self, page, filt=None):
        self.album.page = page
        if filt:
            self.album.filter = filt
        if self.view is not None:
            self.view.page_no, self.view.selected = 0, None
        self.refresh()

    def show(self, page=None):
        if self.view is None:
            self.view = AlbumWidget(self.album)
            self.view.center()
        if page:
            self.set_page(page)
        self.refresh()
        self.view.present()

    def refresh(self):
        if self.view is not None:
            self.view.reload()
