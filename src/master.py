"""
Master data table definitions, encryption, and serving logic.

Shared between app.py and handlers.py to avoid circular imports.
"""

import hashlib
import json
import logging
import os
import time
from base64 import b64encode

from .crypto import encrypt

MASTER_TABLE_NAMES = [
    "albumChallenge", "avatarCombination", "avatarParts", "badstatus", "battleMisc",  # 0-4
    "buff", "burst", "chapter", "colosseum", "colosseumStage",                        # 5-9
    "drawMedalList", "drawMedalType", "drawSkillList", "drawSkillType", "enemyAttack", # 10-14
    "enemy", "evCampaign", "evGroupPattern", "evResource", "evStage",                 # 15-19
    "guiltProb", "initItem", "keyblade", "loginBonus", "material",                    # 20-24
    "medal", "medalMisc", "misc", "mypageBackground", "player",                      # 25-29
    "raidEnemyAttack", "raidEnemy", "raidReward", "raidSetting", "ranking",           # 30-34
    "rankingReward", "reward", "serialcodeReward", "shop", "skillExp",                # 35-39
    "skill", "sphereArray", "sphere", "sphereMasu", "stage",                          # 40-44
    "stamp", "title", "tutorialMisc", "world",                                        # 45-48
]

MASTER_KEY_HEX = "00" * 32
MASTER_AES_KEY = MASTER_KEY_HEX[:32].encode("ascii")

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def _load_json(name):
    path = os.path.join(_DATA_DIR, f"{name}.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return []


def _build_misc_data():
    from .enums import Misc
    entries = []
    for i in range(1, 1001):
        val = 0
        if i == Misc.PLAYER_NAME_MAX_LEN:
            val = 8
        entries.append({"miscId": i, "value": val})
    return entries


MASTER_JSON_DATA = {
    "misc": _load_json("misc") or _build_misc_data(),
    "world": _load_json("world") or [{"worldId": 1, "worldName": "Daybreak Town", "raidBackground": "", "instanceLwf": "", "instance": "", "xPos": 0, "yPos": 0, "rate": 100, "validParts": 0, "partsId": [], "xPostion": [], "yPostion": []}],
    "chapter": _load_json("chapter") or [{"chapterId": 1, "worldId": 1, "name": "Prologue"}],
    "battleMisc": _load_json("battleMisc") or [{"battleMiscId": i, "value": 0} for i in range(1, 101)],
    "keyblade": _load_json("keyblade") or [],
    "initItem": _load_json("initItem"),
    "enemy": _load_json("enemy") or [],
    "enemyAttack": _load_json("enemyAttack") or [],
    "medal": _load_json("medal") or [],
    "skill": _load_json("skill") or [],
    "stage": _load_json("stage") or [],
    "avatarParts": _load_json("avatarParts"),
    "avatarCombination": _load_json("avatarCombination"),
    "material": _load_json("material"),
    "medalMisc": _load_json("medalMisc"),
    "burst": _load_json("burst"),
    "tutorialMisc": _load_json("tutorialMisc"),
    "player": _load_json("player"),
    "buff": _load_json("buff"),
    "reward": _load_json("reward"),
    "raidEnemy": _load_json("raidEnemy"),
    "raidEnemyAttack": _load_json("raidEnemyAttack"),
    "raidSetting": _load_json("raidSetting"),
    "mypageBackground": _load_json("mypageBackground"),
}

# Every other table with a data file is served too (get_master_encrypted reads only this dict).
# evStage: the 1.1.3 dump cleaned + the extra events of data/campaigns.json (events.master_rows). evGroupPattern:
# the 1.1.3 binary has no such table (m011 is evMedalList) and the client never reads it after parsing -> empty.
_NOT_SERVED = {"evGroupPattern"}
for _t in MASTER_TABLE_NAMES:
    if _t not in MASTER_JSON_DATA and _t not in _NOT_SERVED:
        MASTER_JSON_DATA[_t] = _load_json(_t)
MASTER_JSON_DATA["evGroupPattern"] = []
from .events import master_rows as _ev_rows   # noqa: E402
MASTER_JSON_DATA["evStage"] = _ev_rows()
for _r in MASTER_JSON_DATA.get("evCampaign") or []:      # unused stageId slots hold garbage in the dump
    _n = max(0, min(int(_r.get("validStageId", 0)), 5))
    _r["stageId"] = list(_r.get("stageId", []))[:_n] + [0] * (5 - _n)

# 2026-12-25 untested: new: evResource guard at load
# /system/resourceEv (27) serves no event packs: a current evResource row would make the title start a download the
# reply cannot fill. Every row ends in 2016; keep it that way until the packs are served.
_now = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
for _r in MASTER_JSON_DATA.get("evResource") or []:
    if str(_r.get("endTime", "")) > _now:
        logging.getLogger("khux").error("evResource %s ends %s: the client will ask /system/resourceEv for a pack "
                                        "the server does not have", _r.get("resourceId"), _r.get("endTime"))

# every ranking period gets its own dated row (ranking.dated_rows, GUESS: RK5)
from .ranking import dated_rows as _dated_rows   # noqa: E402
MASTER_JSON_DATA["ranking"] = list(MASTER_JSON_DATA.get("ranking") or []) + _dated_rows(MASTER_JSON_DATA.get("ranking") or [])


def encrypt_master_json(data: list, key: bytes = MASTER_AES_KEY) -> tuple[bytes, str]:
    """Encrypt a JSON array for master data download.
    Returns (b64_response_body, md5_hex_of_response_body)."""
    plaintext = json.dumps(data, separators=(",", ":")).encode("utf-8")
    ciphertext = encrypt(plaintext, key)
    b64_data = b64encode(ciphertext)
    md5_hex = hashlib.md5(b64_data).hexdigest()
    return b64_data, md5_hex


_master_cache: dict[str, tuple[bytes, str]] = {}


def get_master_encrypted(table_name: str) -> tuple[bytes, str]:
    """Get encrypted+base64 master data and its MD5, with caching."""
    if table_name not in _master_cache:
        data = MASTER_JSON_DATA.get(table_name, [])
        _master_cache[table_name] = encrypt_master_json(data)
    return _master_cache[table_name]
