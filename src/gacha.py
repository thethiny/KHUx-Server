"""Private-server gacha: banners from data/banners.json, medal pools rebuilt from the medal table.

The original per-banner medal lists (drawMedalList) were server-only and are lost, so the pools are ours:
  standard     - regular character medals (medalId series 1x-3x, medal.type 1), by rarity
  illustrated  - the 6-star specials of series 4x / 14x ("Illustrated", "SP", ...)
  organization - the 6-star Organization XIII medals (series 13x)
  [ids]        - an explicit list; a single id makes the banner a store item (always that medal)
The 9x series (Moogle / Huey / Louie / Dewey / Chip & Dale) are fusion/EXP medals from quests and never drawn.
GachaList::Gacha::init needs validAdd, drawMedalTypeId, drawType, sortId, payType, price, lotCount,
isDayLimited, userLimitedCount, name, description, bannerUrl - the list is entirely server-defined.
"""
import json
import logging
import os
import random
from typing import Optional

logger = logging.getLogger(__name__)

_DATA = os.path.join(os.path.dirname(__file__), "..", "data", "banners.json")
# banner images: drawn by the server (/banner/gacha/<id>.png, 940x136 like the client's Draw_Banner frame) unless
# KHUX_BANNER_URL points at hosted art
BANNER_BASE_URL = os.environ.get("KHUX_BANNER_URL", "http://api.sp.kingdomhearts.com/banner/gacha")
_png_cache: dict = {}


def banner_png(banner_id: int) -> Optional[bytes]:
    b = banner(banner_id)
    if not b:
        return None
    if banner_id not in _png_cache:
        from .events import draw_banner
        _png_cache[banner_id] = draw_banner(b.get("name") or "Medal Draw", b.get("description", "")[:60],
                                            (940, 136), ((20, 40, 110), (60, 150, 220)))
    return _png_cache[banner_id]

_banners: Optional[list] = None
_pools: dict = {}


def banners() -> list:
    global _banners
    if _banners is None:
        with open(_DATA, encoding="utf-8") as f:
            _banners = json.load(f)["banners"]
    return _banners


def banner(banner_id: int) -> Optional[dict]:
    return next((b for b in banners() if b["id"] == banner_id), None)


def _series(medal_id: int) -> int:
    return medal_id // 10000


def pool(name, rare: int) -> list:
    """Medal ids of a pool at one rarity."""
    if isinstance(name, list):
        return list(name)
    key = (name, rare)
    if key not in _pools:
        from .master import MASTER_JSON_DATA
        medals = MASTER_JSON_DATA.get("medal", [])
        series = {"standard": {1, 2, 3}, "illustrated": {4, 14}, "organization": {13}}[name]
        _pools[key] = [m["medalId"] for m in medals
                       if m.get("type") == 1 and m.get("rare") == rare and _series(m["medalId"]) in series]
    return _pools[key]


def unlocked(b: dict, quests_cleared: int) -> bool:
    return quests_cleared >= b.get("unlockQuests", 0)


def lot_count(b: dict) -> int:
    return sum(lot["count"] for lot in b["lots"])


# 2026-12-25 new: draws a banner allows per server day (banner "dayLimit"; 0 = unlimited)
def day_limit(b: dict) -> int:
    return max(int(b.get("dayLimit", 0) or 0), 0)


# 2026-12-25 new: the bonus medals one purchase adds (banner "bonus": {addType, medalIds}; none = addType 1)
def bonus(b: dict) -> tuple:
    """-> (addType, medal ids). addType 1 = no bonus; any other value opens the client's "You got a bonus!" popup
    for the listed medals (they must also be in userMedals)."""
    extra = b.get("bonus") or {}
    ids = [int(m) for m in extra.get("medalIds", []) if m]
    return (int(extra.get("addType", 2)), ids) if ids else (1, [])


# 2026-12-25 new: isDayLimited / userLimitedCount from the banner's day limit
def list_entry(b: dict, remaining: int = 0) -> dict:
    """remaining = draws left today (shown and checked by the client when isDayLimited: 0 disables the button)."""
    return {
        "validAdd": int(bonus(b)[0] != 1), "drawMedalTypeId": b["id"], "drawType": 1, "sortId": b.get("sortId", b["id"]),
        "payType": b.get("payType", 1), "price": b["price"], "lotCount": lot_count(b),
        "isDayLimited": int(day_limit(b) > 0), "userLimitedCount": max(int(remaining), 0) if day_limit(b) else 0,
        "name": b["name"], "description": b["description"],
        "bannerUrl": b.get("bannerUrl") or f"{BANNER_BASE_URL}/{b['id']}.png",
    }


def draw(b: dict) -> list:
    """Medal ids for one purchase of banner b."""
    if isinstance(b["pool"], list) and len(b["pool"]) == 1:
        return [b["pool"][0]] * lot_count(b)
    out = []
    for lot in b["lots"]:
        rates = {int(r): w for r, w in lot["rates"].items() if pool(b["pool"], int(r))}
        for _ in range(lot["count"]):
            rare = random.choices(list(rates), weights=list(rates.values()))[0]
            out.append(random.choice(pool(b["pool"], rare)))
    return out
