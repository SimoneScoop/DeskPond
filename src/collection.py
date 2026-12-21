# -*- coding: utf-8 -*-
"""图鉴存档：每种鱼钓了几条、最大多大、最高品质、在哪钓到，杂物和宝物，钓鱼经验，以及今天的摸鱼战绩。

老存档（第一期以前）读进来时缺的字段一律补默认值，不清空已有记录。
"""
import json
import os
import sys
import time

from . import farm, progression

from .paths import DATA_DIR as APP_SUPPORT, load_json
DEFAULT_PATH = os.path.join(APP_SUPPORT, "collection.json")


class Collection(object):

    def __init__(self, path=None, roster=None):
        # 仅限制进度统计，存取仍保留所有历史记录。
        self._roster = None if roster is None else frozenset(f.id for f in roster)
        self.path = path or DEFAULT_PATH
        self.fish = {}            # id -> {"count", "max_size", "first", "perfect"}
        self.days = {}            # "YYYY-MM-DD" -> {"caught", "escaped", "junk"}
        self.items = {}           # 杂物 id -> 条数
        self.treasure = {}        # 宝箱开出的东西 id -> 累计个数（图鉴展示用）
        self.inventory = {}       # 手上还有的 id -> 个数（鱼饵会被用掉；种子留给第三期）
        self.xp = 0
        self.crops = {}           # 收获过的作物 id -> 个数
        self.farm = [None, None, None]   # 3 块地：None 或 {"seed", "days"}
        self.farm_gift = ""       # 上次送种子的日期
        self.farm_started = False # 送过新手种子包没有
        self.farm_plan = [None] * 6   # 每块地下次种什么（None = 自动，当季优先）
        self.gold = 0             # 金币
        self.gear = {}            # 钓具：{"rod", "rods", "tackle", "tackles"}（见 gear.py）
        self.shipping = []        # 出货箱待卖清单：[{"kind", "id", "quality", "count", "price"}]
        self.load()

    def load(self):
        try:
            data = load_json(self.path)
        except (IOError, OSError, ValueError):
            return
        self.fish = data.get("fish", {})
        self.days = data.get("days", {})
        self.items = data.get("items", {})
        self.treasure = data.get("treasure", {})
        self.inventory = data.get("inventory", {})
        self.xp = int(data.get("xp", 0))
        self.crops = data.get("crops", {})
        self.farm = data.get("farm") or [None, None, None]
        self.farm_gift = data.get("farm_gift", "")
        self.farm_started = bool(data.get("farm_started", False))
        # v2.0.0 冬季可能只写入领取标记。仅修复从未播种、收获且没有种子的空档。
        if (self.farm_started and self.farm_gift and not any(self.farm)
                and not self.crops and not any(self.count(s) for s in farm.CROPS)):
            self.farm_started = False
            self.farm_gift = ""
        plan = data.get("farm_plan") or []
        self.farm_plan = [(str(plan[i]) if i < len(plan) and plan[i] else None) for i in range(6)]
        self.gold = int(data.get("gold", 0))
        self.gear = data.get("gear") or {}
        raw_ship = data.get("shipping") or []
        self.shipping = [
            {"kind": str(e.get("kind", "fish")), "id": str(e.get("id", "")),
             "quality": int(e.get("quality", 0)), "count": int(e.get("count", 0)),
             "price": int(e.get("price", 0))}
            for e in raw_ship if isinstance(e, dict) and int(e.get("count", 0)) > 0 and e.get("id")
        ]
        for e in self.fish.values():
            e.setdefault("best_quality", 0)
            e.setdefault("spots", [])
            e.setdefault("perfect", 0)

    def save(self):
        try:
            d = os.path.dirname(self.path)
            if d and not os.path.isdir(d):
                os.makedirs(d)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"fish": self.fish, "days": self.days, "items": self.items,
                           "treasure": self.treasure, "inventory": self.inventory,
                           "xp": self.xp, "crops": self.crops, "farm": self.farm,
                           "farm_gift": self.farm_gift, "farm_started": self.farm_started, "farm_plan": self.farm_plan,
                           "gold": self.gold,
                           "gear": self.gear,
                           "shipping": self.shipping}, fh,
                          ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except (IOError, OSError) as exc:
            sys.stderr.write("[Collection] 保存失败: %s\n" % exc)

    @staticmethod
    def today(t=None):
        return time.strftime("%Y-%m-%d", t or time.localtime())

    def _day(self, t=None):
        day = self.days.setdefault(self.today(t), {"caught": 0, "escaped": 0})
        day.setdefault("junk", 0)
        return day

    # MARK: 等级

    @property
    def level(self):
        return progression.level_for(self.xp)

    def add_xp(self, n):
        """加经验，返回升到的新等级（没升级返回 None）。不单独存盘，跟着这一竿的记录一起存。"""
        before = self.level
        self.xp += max(0, int(n))
        after = self.level
        return after if after > before else None

    # MARK: 记录

    def record_catch(self, fish_id, size, perfect=False, t=None, quality=0, spot=None):
        """记录一条。返回 (是不是新鱼种, 是不是破纪录)。"""
        fish_id = str(fish_id)
        entry = self.fish.get(fish_id)
        is_new = entry is None
        if is_new:
            entry = {"count": 0, "max_size": 0, "perfect": 0, "best_quality": 0, "spots": [],
                     "first": time.strftime("%Y-%m-%d %H:%M", t or time.localtime())}
            self.fish[fish_id] = entry
        record = size > entry["max_size"] and not is_new
        entry["count"] += 1
        entry["max_size"] = max(entry["max_size"], size)
        if perfect:
            entry["perfect"] = entry.get("perfect", 0) + 1
        entry["best_quality"] = max(entry.get("best_quality", 0), int(quality))
        if spot and spot not in entry.setdefault("spots", []):
            entry["spots"].append(spot)
        self._day(t)["caught"] += 1
        self.save()
        return is_new, record

    def record_junk(self, item_id, t=None):
        item_id = str(item_id)
        self.items[item_id] = self.items.get(item_id, 0) + 1
        self._day(t)["junk"] += 1
        self.save()

    def record_treasure(self, items):
        for item_id, n in items:
            item_id = str(item_id)
            self.treasure[item_id] = self.treasure.get(item_id, 0) + n
            self.inventory[item_id] = self.inventory.get(item_id, 0) + n
        self.save()

    def give(self, item_id, n=1):
        item_id = str(item_id)
        self.inventory[item_id] = self.inventory.get(item_id, 0) + n
        self.save()

    def record_harvest(self, crop_id, bait=1, gold=0, ship_price=0):
        """收获一个作物：记进图鉴，换鱼饵；自动卖加 gold，出货箱模式按 ship_price 存入出货箱。"""
        crop_id = str(crop_id)
        self.crops[crop_id] = self.crops.get(crop_id, 0) + 1
        self.inventory[progression.BAIT] = self.inventory.get(progression.BAIT, 0) + bait
        if gold:
            self.gold += int(gold)
        elif ship_price:
            self._push_shipping("crop", crop_id, 1, int(ship_price), 0)
        self.save()

    # MARK: 出货箱

    def _push_shipping(self, kind, item_id, count, price, quality=0):
        kind, item_id = str(kind), str(item_id)
        count, price, quality = int(count), max(1, int(price)), int(quality)
        if count <= 0:
            return
        for entry in self.shipping:
            if entry["kind"] == kind and entry["id"] == item_id and entry["quality"] == quality:
                entry["count"] += count
                entry["price"] = price
                return
        self.shipping.append({"kind": kind, "id": item_id, "quality": quality,
                              "count": count, "price": price})

    def add_shipping(self, kind, item_id, count=1, price=0, quality=0):
        """放进待出货箱并保存。"""
        self._push_shipping(kind, item_id, count, price, quality)
        self.save()

    def shipping_total(self):
        """返回 (待出货总件数, 预估总金币)。"""
        cnt = sum(e["count"] for e in self.shipping)
        val = sum(e["count"] * e["price"] for e in self.shipping)
        return cnt, val

    def sell_shipping_item(self, kind, item_id, quality=0):
        """卖出出货箱里指定的某一种物品，返回 (卖出件数, 入账金币)。"""
        kind, item_id, quality = str(kind), str(item_id), int(quality)
        for i, entry in enumerate(self.shipping):
            if entry["kind"] == kind and entry["id"] == item_id and entry["quality"] == quality:
                cnt = entry["count"]
                earned = cnt * entry["price"]
                self.shipping.pop(i)
                self.gold += earned
                self.save()
                return cnt, earned
        return 0, 0

    def sell_all_shipping(self):
        """一键全部出货，返回 (卖出总件数, 总入账金币)。"""
        cnt, earned = self.shipping_total()
        if cnt <= 0:
            return 0, 0
        self.shipping = []
        self.gold += earned
        self.save()
        return cnt, earned

    def migrate_minerals_to_shipping(self):
        """把老存档里吃灰的宝箱宝石/矿石自动移入出货箱，方便玩家一键变现。"""
        from . import gear
        moved = False
        for mid in progression.MINERALS:
            n = int(self.inventory.get(mid, 0))
            if n > 0:
                self._push_shipping("mineral", mid, n, gear.mineral_price(mid), 0)
                self.inventory.pop(mid, None)
                moved = True
        if moved:
            self.save()
        return moved

    def count(self, item_id):
        return self.inventory.get(str(item_id), 0)

    def use_item(self, item_id):
        """用掉一个（比如鱼饵）。没有就返回 False。"""
        item_id = str(item_id)
        if self.inventory.get(item_id, 0) <= 0:
            return False
        self.inventory[item_id] -= 1
        self.save()
        return True

    def record_escape(self, t=None):
        self._day(t)["escaped"] += 1
        self.save()

    def caught_species(self):
        if self._roster is None:
            return len(self.fish)
        return len(self._roster.intersection(self.fish))

    def total_caught(self):
        return sum(e["count"] for e in self.fish.values())

    def week_stats(self, t=None):
        """本周（周一到今天）累计的钓到 / 跑了 / 杂物。"""
        import datetime
        t = t or time.localtime()
        today = datetime.date(t.tm_year, t.tm_mon, t.tm_mday)
        monday = today - datetime.timedelta(days=today.weekday())
        out = {"caught": 0, "escaped": 0, "junk": 0}
        for key, day in self.days.items():
            try:
                d = datetime.date(*[int(v) for v in key.split("-")])
            except (ValueError, TypeError):
                continue
            if monday <= d <= today:
                for k in out:
                    out[k] += day.get(k, 0)
        return out

    def today_stats(self, t=None):
        day = {"caught": 0, "escaped": 0, "junk": 0}
        day.update(self.days.get(self.today(t), {}))
        return day
