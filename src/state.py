"""Per-user inventory and progress, stored as one JSON document per user (models.UserState).

Shapes follow what the v1.0.1 client parses:
  medals:    UserMedal  {userMedalId, medalId, level, exp, attack/defense/burstUpperNumber, lock, upperCost,
                         guiltFactor, userSkills, getDatetime}
  keyblades: UserKeyblade {userKeybladeId, category, keybladeId, deckMedals, burst, totalAttack, totalDefense,
                         isFavorite, getDatetime}
  materials: {materialId: number}
  stages:    {stageId: {"clearMissionIds": [...], "luxRecord": n, "clears": n}}
  titles:    UserTitle::Title {userTitleId (uint64, IsUint64), titleId (int, IsInt)} - nothing else is read
             (hole::network::api::UserTitle::Title::init, 0x4A1620); one record per owned title master id

  spheres:   {sphereBoardId: UserSphere::Sphere} - Avatar Boards owned (see the "avatar boards" section)
  avatar_parts: [UserAvatarParts::Part {userAvatarPartsId (uint64), partsType, avatarPartsId, getDatetime}]

A new user starts from the initItem master table (category 3 = medal with equipNo = deck slot, 7 = title,
13 = keyblade, 25 = avatar board, 100 = avatar part).
"""
import json
import time

from .master import MASTER_JSON_DATA
from .models import UserState

ITEM_MEDAL = 3        # reward/item type ids (SceneUtil::setItemImageData): 3 medal, 5 material, 7 title, 13 keyblade
ITEM_MATERIAL = 5
ITEM_TITLE = 7
ITEM_KEYBLADE = 13
ITEM_AVATAR_PARTS = (18, 19, 20, 23)   # avatar set / parts (rewardId = avatarParts master id)
# 2026-12-25 untested: new: reward types 12 / 24
ITEM_SPHERE = 12      # Avatar Board unlock (rewardId = sphereBoardId)
ITEM_STAMP = 24
INIT_SPHERE = 25      # initItem category: Avatar Board owned from the start
INIT_AVATAR_PART = 100  # initItem category: avatar part owned from the start


def deck_slots(keyblade_id):
    """Medal slots of a keyblade: keyblade.validConsist (3-5). The client sizes the deck from the length of
    UserKeyblade.deckMedals (Keyblade::init, capped at 5), so a keyblade sent with [] shows no slots and cannot
    take medals; empty slots are 0."""
    row = next((k for k in MASTER_JSON_DATA.get("keyblade") or [] if k["keybladeId"] == keyblade_id), None)
    return min(max(row.get("validConsist", 3), 1), 5) if row else 3


def fit_deck(medal_ids, keyblade_id):
    """A deck list padded with 0 (or trimmed) to the keyblade's slot count."""
    n = deck_slots(keyblade_id)
    ids = [int(m) for m in medal_ids][:n]
    return ids + [0] * (n - len(ids))


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


now = _now        # server time as the client's date strings ("YYYY-MM-DD HH:MM:SS", UTC)


def new_medal(uid, medal_id):
    return {"userMedalId": uid, "medalId": medal_id, "level": 1, "exp": 0,
            "attackUpperNumber": 0, "defenseUpperNumber": 0, "burstUpperNumber": 0,
            "lock": 0, "upperCost": 0, "guiltFactor": 0, "userSkills": [], "getDatetime": _now()}


def _initial(user):
    init = MASTER_JSON_DATA.get("initItem") or []
    st = {"medals": [], "keyblades": [], "materials": {}, "stages": {}, "next_medal": 1, "next_keyblade": 1}
    deck = {}
    for row in sorted(init, key=lambda r: r["id"]):
        if row["category"] == ITEM_MEDAL:
            m = new_medal(st["next_medal"], row["itemId"])
            st["next_medal"] += 1
            st["medals"].append(m)
            if row["equipType"] == 3 and row["equipNo"]:
                deck[row["equipNo"]] = m["userMedalId"]
    for row in sorted(init, key=lambda r: r["id"]):
        if row["category"] == ITEM_KEYBLADE:
            kb = {"userKeybladeId": st["next_keyblade"], "category": 0, "keybladeId": row["itemId"],
                  "deckMedals": [deck[k] for k in sorted(deck)], "burst": 0,
                  "totalAttack": 3960, "totalDefense": 3747, "isFavorite": 1, "getDatetime": _now()}
            st["next_keyblade"] += 1
            st["keyblades"].append(kb)
    # Accounts created before this store already drew the tutorial gacha medal (KH II King Mickey) and saw
    # it equipped in slot 1; keep that so the client's view and the server agree.
    if user is not None and user.tutorial_phase >= 100:
        m = new_medal(st["next_medal"], 33043)
        st["next_medal"] += 1
        st["medals"].append(m)
        if st["keyblades"]:
            st["keyblades"][0]["deckMedals"][0] = m["userMedalId"]
    if user is not None and user.last_clear_stage_id:
        for sid in story_order():
            if sid > user.last_clear_stage_id:
                break
            st["stages"][str(sid)] = {"clearMissionIds": [], "luxRecord": 0, "clears": 1}
    return st                                  # titles: State.__enter__ -> ensure_titles


class State:
    """with State(user, db) as st: ... - loads (or creates) the user's document and saves it on exit."""

    def __init__(self, user, db):
        self.user, self.db = user, db

    # 2026-12-25 new: older saves get a skills list
    def __enter__(self):
        row = self.db.get(UserState, self.user.id) if self.user else None
        if row is None:
            self.row = UserState(user_id=self.user.id, data="{}") if self.user else None
            self.data = _initial(self.user)
        else:
            self.row = row
            self.data = json.loads(row.data)
        for kb in self.data.get("keyblades", []):          # older saves have unsized decks
            kb["deckMedals"] = fit_deck(kb.get("deckMedals", []), kb["keybladeId"])
        ensure_titles(self.data)                           # older saves have no titles
        ensure_avatar_parts(self.data)                     # older saves have no avatar parts
        self.data.setdefault("spheres", {})                # Avatar Boards: filled by sync_spheres
        self.data.setdefault("skills", [])                 # older saves have no skills
        _record(self.data)                                 # older saves: seed the profile record before counting
        ensure_coordinates(self.data, self.user)           # older saves have no outfits
        album = self.data.setdefault("album", [])          # older saves: seed the Album from the medals owned
        for m in self.data.get("medals", []):
            if m["medalId"] not in album:
                album.append(m["medalId"])
        return self.data

    def __exit__(self, *exc):
        if self.row is not None and exc[0] is None:
            self.row.data = json.dumps(self.data)
            self.db.add(self.row)
        return False


# --------------------------------------------------------------------------- outfits (UserAvatar::Coordinate)
# The Outfits screen (SceneAvatarEdit::initMyCordinateButton) keeps the userAvatars whose myCoordinateNo is 1..6 and
# selects the one equal to userDetail.equipCoordinateNo (7 is read as 1); with none it indexes an empty vector and
# throws out_of_range. Slot 1 is seeded from the avatar made in the tutorial (the User columns).
COORDINATE_SLOTS = 6
COORDINATE_KEYS = ("gender", "hairPartsId", "hairColorPartsId", "facePartsId", "bodyPartsId", "skinPartsId")


def ensure_coordinates(st, user):
    if user is None or st.get("coordinates"):
        return
    acc = [int(x) for x in user.accessories_parts_ids.split(",") if x] if user.accessories_parts_ids else []
    st["coordinates"] = [{"myCoordinateNo": 1, "gender": user.gender, "hairPartsId": user.hair_parts_id,
                          "hairColorPartsId": user.hair_color_parts_id, "facePartsId": user.face_parts_id,
                          "bodyPartsId": user.body_parts_id, "skinPartsId": user.skin_parts_id,
                          "accessoriesPartsIds": acc}]


def set_coordinate(st, c):
    """Insert or replace one outfit from an updateAvatarData entry; returns the stored record (or None)."""
    no = int(c.get("myCoordinateNo", 0))
    if not 1 <= no <= COORDINATE_SLOTS:
        return None
    rec = {"myCoordinateNo": no, **{k: int(c.get(k, 0)) for k in COORDINATE_KEYS},
           "accessoriesPartsIds": [int(x) for x in c.get("accessoriesPartsIds", [])][:5]}
    st["coordinates"] = [x for x in st.get("coordinates", []) if x["myCoordinateNo"] != no] + [rec]
    st["coordinates"].sort(key=lambda x: x["myCoordinateNo"])
    return rec


def load(user, db):
    """Snapshot for responses (a new user's seeded state is saved on first access)."""
    with State(user, db) as st:
        return st


# --------------------------------------------------------------------------- mutations
# 2026-12-25 new: a medal can arrive with a skill (reward skillType / skillId / skillLv); counts the profile record
def add_medal(st, medal_id, skill=None):
    """skill = (skillType, skillId, skillLv) from the reward table (see assign_skill), or None."""
    m = new_medal(st["next_medal"], medal_id)
    st["next_medal"] += 1
    st["medals"].append(m)
    if medal_id not in st.setdefault("album", []):       # the Album: every medal ever owned (GUESS: A1)
        st["album"].append(medal_id)
    if skill:
        assign_skill(st, m, *skill)
    record(st, "getMedal")
    rare = int(medal_row(medal_id).get("rare", 0) or 0)
    if 1 <= rare <= 6:
        record(st, "getStar%dMedal" % rare)
    return m


_MEDALS = None


# 2026-12-25 new: medal master row by id (cached)
def medal_row(medal_id):
    global _MEDALS
    if _MEDALS is None:
        _MEDALS = {r["medalId"]: r for r in MASTER_JSON_DATA.get("medal") or []}
    return _MEDALS.get(medal_id) or {}


# 2026-12-25 new: removes medals with the skills they carry and empties their deck slots
def remove_medals(st, ids):
    ids = set(ids)
    gone = [sid for m in st["medals"] if m["userMedalId"] in ids for sid in m.get("userSkills", [])]
    st["medals"] = [m for m in st["medals"] if m["userMedalId"] not in ids]
    for kb in st["keyblades"]:
        kb["deckMedals"] = [0 if mid in ids else mid for mid in kb["deckMedals"]]
    remove_skills(st, gone)


# --------------------------------------------------------------------------- skills (UserSkill::Skill)
# Record: {userSkillId u64, skillId, level, exp (cumulative), userMedalId u64 (the carrier), getDatetime}. The link
# is two-way and both sides must agree: Skill.userMedalId (the battle finds a medal's skill by it) and
# Medal.userSkills = [userSkillId] (int32 array, at most 2: more overrun the client's record). The client rolls the
# triggers and applies the effects; the server only keeps the records. level must match exp: the medal detail draws
# the EXP bar from the skillExp curve. A medal and its skill always go out in the same reply (skills_of).
# skillType in the reward tables: 1 none, 2 random, 3 fixed skillId at skillLv.
SKILL_NONE, SKILL_RANDOM, SKILL_FIXED = 1, 2, 3
MEDAL_SKILL_CAP = 2
SKILL_ID_LIMIT = 0x7FFFFFFF        # Medal.userSkills is int32
_SKILLS = None


def skill_row(skill_id):
    global _SKILLS
    if _SKILLS is None:
        _SKILLS = {r["skillId"]: r for r in MASTER_JSON_DATA.get("skill") or []}
    return _SKILLS.get(skill_id)


# 2026-12-25 new: cumulative EXP needed for a skill level (skillExp curve)
def skill_exp_at(row, level):
    """expAt(L) = trunc(E1 * ((L - 1) / (E0 - 1)) ^ (E2 / 10000)) with skillExp[expType].value = [E0, E1, E2].
    expType 1 = [30, 12132, 13500]: expAt(1) = 0, expAt(2) = 126, expAt(10) = 2856."""
    v = next((r["value"] for r in MASTER_JSON_DATA.get("skillExp") or [] if r["expId"] == row.get("expType", 1)), None)
    if not v or v[0] <= 1 or level <= 1:
        return 0
    return int(v[1] * pow((level - 1) / (v[0] - 1.0), v[2] / 10000.0))


# 2026-12-25 new: level reached with a cumulative EXP
def skill_level_for(row, exp):
    lv, top = 1, max(int(row.get("maxLv", 1) or 1), 1)
    while lv < top and exp >= skill_exp_at(row, lv + 1):
        lv += 1
    return lv


# 2026-12-25 new: the skill a "random skill" reward gives (GUESS: SK1)
def random_skill_id():
    """A random rank-1 skill (Attack Boost I, Poison, Paralysis, Sleep, Defense Boost I, Attack Boost All I)."""
    import random
    ids = [r["skillId"] for r in MASTER_JSON_DATA.get("skill") or [] if r.get("rank") == 1]
    return random.choice(ids) if ids else 0


# 2026-12-25 new: how many skills a medal can carry (medal.skillSlot, at most 2)
def skill_slots(medal):
    return min(int(medal_row(medal["medalId"]).get("skillSlot", 0) or 0), MEDAL_SKILL_CAP)


# 2026-12-25 new: creates a skill record on a medal
def add_skill(st, medal, skill_id, level=1, exp=None, slots=None):
    """Returns the new record, or None when the skill is unknown or the medal has no free slot. exp None = the
    level's own EXP; else the level follows the EXP. slots overrides the medal's skillSlot (a fixed skill named by
    the data, e.g. the skillSlot-0 Scrooge carriers of the Avatar Boards, always fits one)."""
    row = skill_row(skill_id)
    cap = skill_slots(medal) if slots is None or medal is None else min(slots, MEDAL_SKILL_CAP)
    if row is None or medal is None or len(medal.get("userSkills", [])) >= cap:
        return None
    if exp is None:
        level = min(max(int(level or 1), 1), max(int(row.get("maxLv", 1) or 1), 1))
        exp = skill_exp_at(row, level)
    else:
        exp = max(int(exp), 0)
        level = skill_level_for(row, exp)
    st.setdefault("skills", [])
    uid = max(int(st.get("next_skill", 1)), max((s["userSkillId"] for s in st["skills"]), default=0) + 1)
    if uid > SKILL_ID_LIMIT:
        return None
    rec = {"userSkillId": uid, "skillId": skill_id, "level": level, "exp": exp,
           "userMedalId": medal["userMedalId"], "getDatetime": _now()}
    st["next_skill"] = uid + 1
    st["skills"].append(rec)
    medal.setdefault("userSkills", []).append(uid)
    return rec


# 2026-12-25 new: a reward's skillType / skillId / skillLv applied to a new medal
def assign_skill(st, medal, skill_type, skill_id=0, skill_lv=1):
    if skill_type == SKILL_RANDOM:
        return add_skill(st, medal, random_skill_id(), 1)          # GUESS: SK1 (level 1)
    if skill_type == SKILL_FIXED and skill_id:
        return add_skill(st, medal, skill_id, skill_lv, slots=max(skill_slots(medal), 1))
    return None


def find_skill(st, skill_id):
    return next((s for s in st.get("skills", []) if s["userSkillId"] == skill_id), None)


# 2026-12-25 new: the skill records carried by some medals (sent beside them)
def skills_of(st, medals):
    ids = {sid for m in medals for sid in m.get("userSkills", [])}
    return [dict(s) for s in st.get("skills", []) if s["userSkillId"] in ids]


# 2026-12-25 new: deletes skill records and unlinks them from their medals; returns the medals changed
def remove_skills(st, ids):
    ids = set(ids)
    if not ids:
        return []
    st["skills"] = [s for s in st.get("skills", []) if s["userSkillId"] not in ids]
    changed = []
    for m in st["medals"]:
        if ids & set(m.get("userSkills", [])):
            m["userSkills"] = [sid for sid in m["userSkills"] if sid not in ids]
            changed.append(m)
    return changed


# 2026-12-25 new: moves a skill record onto another medal (0 = none); returns the medals changed
def attach_skill(st, skill, medal):
    changed = []
    old = next((m for m in st["medals"] if m["userMedalId"] == skill["userMedalId"]), None)
    if old is not None and skill["userSkillId"] in old.get("userSkills", []):
        old["userSkills"] = [sid for sid in old["userSkills"] if sid != skill["userSkillId"]]
        changed.append(old)
    skill["userMedalId"] = medal["userMedalId"] if medal else 0
    if medal is not None:
        medal.setdefault("userSkills", []).append(skill["userSkillId"])
        if medal not in changed:
            changed.append(medal)
    return changed


def skill_list(st):
    return [dict(s) for s in st.get("skills", [])]


# --------------------------------------------------------------------------- profile record (UserProfile::Record)
# UserProfile::Record::init needs all 53 keys (uint64). Counted ones live in st["record"] (record / record_best /
# record_rank); the rest are read from the state when the profile is built (user_record).
RECORD_KEYS = (
    "login continueLogin getMoney getSpherePoint useMoney sellMedal sellMedalCount sellMaterial sellMaterialCount "
    "getKizunaPoint useKizunaPoint zukanMedal yamiSpeedZukan yamiPowerZukan yamiMagicZukan hikariSpeedZukan "
    "hikariPowerZukan hikariMagicZukan getMedal medalEnhanceSuccess medalEnhanceBigSuccess medalEnhanceGreatSuccess "
    "medalEvolveSuccess keybladeEnhance useMaterial kizunaDraw raiseDraw getStar1Medal getStar2Medal getStar3Medal "
    "getStar4Medal getStar5Medal getStar6Medal stageClear challengeClear dropEnemy dropMimic dropRareEnemy "
    "bossBattleJoinMe bossBattleJoinOther dropBoss getLux getLuxMax dropParts maxDamageOneTurn openTreasure "
    "getMaterial openAllSphere openGrid unionPersonalRankingHighest unionPartyRankingHighest "
    "totalPersonalRankingHighest colosseumRankingHighest").split()
# medal.attribute / medal.darklight -> the Album counters (GUESS: RC1)
_ZUKAN = {(1, 1): "hikariPowerZukan", (1, 2): "hikariSpeedZukan", (1, 3): "hikariMagicZukan",
          (2, 1): "yamiPowerZukan", (2, 2): "yamiSpeedZukan", (2, 3): "yamiMagicZukan"}


def _record(st):
    rec = st.get("record")
    if rec is None:                     # older saves: seed what can be read back from the state
        rec = st["record"] = {}
        for m in st.get("medals", []):
            rec["getMedal"] = rec.get("getMedal", 0) + 1
            rare = int(medal_row(m["medalId"]).get("rare", 0) or 0)
            if 1 <= rare <= 6:
                rec["getStar%dMedal" % rare] = rec.get("getStar%dMedal" % rare, 0) + 1
        rec["stageClear"] = sum(r.get("clears", 0) for r in st.get("stages", {}).values())
        rec["challengeClear"] = sum(len(r.get("clearMissionIds", [])) for r in st.get("stages", {}).values())
    return rec


# 2026-12-25 new: adds to a counted profile record
def record(st, key, n=1):
    if n:
        rec = _record(st)
        rec[key] = max(int(rec.get(key, 0)) + int(n), 0)


# 2026-12-25 new: keeps the highest value of a profile record
def record_best(st, key, value):
    rec = _record(st)
    rec[key] = max(int(rec.get(key, 0)), int(value or 0))


# 2026-12-25 new: keeps the best (lowest non-zero) ranking place
def record_rank(st, key, rank):
    rank = int(rank or 0)
    rec = _record(st)
    if rank > 0 and (not rec.get(key) or rank < rec[key]):
        rec[key] = rank


# 2026-12-25 new: the 53 profile counters
def user_record(st, user=None):
    out = dict.fromkeys(RECORD_KEYS, 0)
    out.update({k: int(v) for k, v in _record(st).items() if k in out})
    album = st.get("album", [])
    out["zukanMedal"] = len(album)
    for mid in album:
        row = medal_row(mid)
        key = _ZUKAN.get((row.get("darklight"), row.get("attribute")))
        if key:
            out[key] += 1
    lb = st.get("loginbonus") or {}
    out["login"] = max(int(lb.get("total", 0)), 1)
    out["continueLogin"] = max(int(lb.get("run", 0)), 1)
    boards = st.get("spheres", {}).values()
    out["openAllSphere"] = sum(1 for b in boards if b.get("status") == SPHERE_COMPLETE)
    out["openGrid"] = sum(len(b.get("unlockMasuIds", [])) for b in boards)
    if user is not None:
        out["getLux"] = int(user.total_lux or 0)
    return {k: max(int(v), 0) for k, v in out.items()}


def add_keyblade(st, keyblade_id):
    """A new keyblade with an empty deck (the player equips medals in deck edit; /user/keyblade/update)."""
    kb = {"userKeybladeId": st["next_keyblade"], "category": 0, "keybladeId": keyblade_id,
          "deckMedals": fit_deck([], keyblade_id),
          "burst": 0, "totalAttack": 0, "totalDefense": 0, "isFavorite": 0, "getDatetime": _now()}
    st["next_keyblade"] += 1
    st["keyblades"].append(kb)
    return kb


def add_material(st, material_id, n):
    k = str(material_id)
    st["materials"][k] = st["materials"].get(k, 0) + n


def materials_list(st):
    """UserMaterial::Material needs userMaterialId + materialId + number; one stack per material, so the
    material id doubles as the user material id."""
    return [{"userMaterialId": int(k), "materialId": int(k), "number": v}
            for k, v in sorted(st["materials"].items(), key=lambda x: int(x[0]))]


# --------------------------------------------------------------------------- titles
_TITLE_IDS = None


def title_ids():
    """Every title master id (title.json)."""
    global _TITLE_IDS
    if _TITLE_IDS is None:
        _TITLE_IDS = {t["titleId"] for t in MASTER_JSON_DATA.get("title") or []}
    return _TITLE_IDS


def default_title_ids():
    """Titles every player owns: the initItem category-7 rows (1001-1008), which are exactly the title master's
    category 1 / require 1 "Default Title" rows; both are taken so neither source alone can empty the picker."""
    ids = [r["itemId"] for r in sorted(MASTER_JSON_DATA.get("initItem") or [], key=lambda r: r["id"])
           if r.get("category") == ITEM_TITLE]
    ids += [t["titleId"] for t in MASTER_JSON_DATA.get("title") or [] if t.get("category") == 1]
    return list(dict.fromkeys(ids))


def owned_title_ids(st):
    return {t["titleId"] for t in st.get("titles", [])}


def add_title(st, title_id):
    """Give a title. Titles are unique per player: returns the new UserTitle record, or None when it is already
    owned or not a title master id (the picker shows master rows only)."""
    try:
        title_id = int(title_id)
    except (TypeError, ValueError):
        return None
    st.setdefault("titles", [])
    known = title_ids()
    if title_id <= 0 or title_id > 0x7FFFFFFF or (known and title_id not in known)             or title_id in owned_title_ids(st):
        return None
    uid = max(int(st.get("next_title", 1)), max((t["userTitleId"] for t in st["titles"]), default=0) + 1)
    rec = {"userTitleId": uid, "titleId": title_id}
    st["next_title"] = uid + 1
    st["titles"].append(rec)
    return rec


def title_mark(st):
    """Pass to titles_since() to get the titles granted in between (userTitleIds only grow)."""
    return int(st.get("next_title", 1))


def titles_since(st, mark):
    return [dict(t) for t in st.get("titles", []) if t["userTitleId"] >= mark]


# 2026-12-25 untested: new: mark for granted_since
def grant_mark(st):
    """Pass to granted_since() to get the keyblades, avatar parts and titles given in between (their ids only
    grow); the item lists of an update reply are deltas the client upserts."""
    return int(st.get("next_keyblade", 1)), int(st.get("next_avatar_part", 1)), title_mark(st)


# 2026-12-25 untested: new: keyblades/parts/titles granted since a mark
def granted_since(st, mark):
    kb, part, title = mark
    return {"userKeyblades": [dict(k) for k in st.get("keyblades", []) if k["userKeybladeId"] >= kb],
            "userAvatarParts": [dict(p) for p in st.get("avatar_parts", []) if p["userAvatarPartsId"] >= part],
            "userTitles": titles_since(st, title)}


def stage_titles(row, mission_ids=None, cleared=True):
    """Title ids a stage gives: clearGetTitle (validClearGetTitle) and first-clear items of type 7 when `cleared`,
    plus the type-7 rewards of the given missions (1-based ids)."""
    out = []
    if cleared:
        if row.get("validClearGetTitle") and row.get("clearGetTitle"):
            out.append(row["clearGetTitle"])
        types, ids = row.get("clearGetItemType") or [], row.get("clearGetItemId") or []
        for k in range(min(row.get("validClearGetItem", 0), len(types), len(ids))):
            if types[k] == ITEM_TITLE:
                out.append(ids[k])
    types, ids = row.get("submissionRewardType") or [], row.get("submissionItemId") or []
    for mid in mission_ids or []:
        k = mid - 1 if isinstance(mid, int) else -1
        if 0 <= k < min(row.get("validSubmission", 0), len(types), len(ids)) and types[k] == ITEM_TITLE:
            out.append(ids[k])
    return out


def ensure_titles(st):
    """Default titles always owned. A save from before titles existed also gets the titles of the stages and
    missions it already cleared (stage clears never granted them)."""
    if "titles" not in st:
        st["titles"], st["next_title"] = [], 1
        for tid in default_title_ids():
            add_title(st, tid)
        for sid, rec in (st.get("stages") or {}).items():
            row = stage_row(int(sid)) if str(sid).isdigit() else None
            if row:
                for tid in stage_titles(row, (rec or {}).get("clearMissionIds", [])):
                    add_title(st, tid)
    else:
        for tid in default_title_ids():
            add_title(st, tid)


# --------------------------------------------------------------------------- stages
_STORY = None


def story_order():
    """Story quest stage ids in play order: stage master rows with stageKind 1, by their `id` (quest No.)."""
    global _STORY
    if _STORY is None:
        rows = [s for s in MASTER_JSON_DATA.get("stage") or [] if s.get("stageKind") == 1]
        _STORY = [s["stageId"] for s in sorted(rows, key=lambda s: s["id"])]
    return _STORY


def stage_row(stage_id):
    return next((s for s in MASTER_JSON_DATA.get("stage") or [] if s["stageId"] == stage_id), None)


# --------------------------------------------------------------------------- avatar parts
_PARTS = None
_LEGACY_PARTS = (30001, 30002, 20001, 20002, 40001, 40002)   # what /user/avatar/parts served before this store


def parts_master():
    global _PARTS
    if _PARTS is None:
        _PARTS = {r["avatarPartsId"]: r for r in MASTER_JSON_DATA.get("avatarParts") or []}
    return _PARTS


def add_avatar_part(st, parts_id):
    """Give an avatar part (or outfit set; both are avatarParts master rows). Unique per player: returns the new
    UserAvatarParts::Part record, or None when already owned / not an avatarParts id."""
    try:
        parts_id = int(parts_id)
    except (TypeError, ValueError):
        return None
    st.setdefault("avatar_parts", [])
    master = parts_master()
    if parts_id <= 0 or parts_id > 0x7FFFFFFF or (master and parts_id not in master) \
            or any(p["avatarPartsId"] == parts_id for p in st["avatar_parts"]):
        return None
    uid = max(int(st.get("next_avatar_part", 1)), max((p["userAvatarPartsId"] for p in st["avatar_parts"]), default=0) + 1)
    rec = {"userAvatarPartsId": uid, "partsType": int((master.get(parts_id) or {}).get("partsType", 0)),
           "avatarPartsId": parts_id, "getDatetime": _now()}
    st["next_avatar_part"] = uid + 1
    st["avatar_parts"].append(rec)
    return rec


def ensure_avatar_parts(st):
    """Avatar parts owned from the start: the initItem category-100 rows (falls back to the six parts the
    server used to hard-code when initItem has none)."""
    if "avatar_parts" in st:
        return
    st["avatar_parts"], st["next_avatar_part"] = [], 1
    ids = [r["itemId"] for r in sorted(MASTER_JSON_DATA.get("initItem") or [], key=lambda r: r["id"])
           if r.get("category") == INIT_AVATAR_PART] or list(_LEGACY_PARTS)
    for pid in ids:
        add_avatar_part(st, pid)


# --------------------------------------------------------------------------- avatar boards (sphere)
# Client side (v1.0.1): hole::network::api::UserSphere::Sphere::init (0x4A5AEC) reads one owned board as
#   {userSphereBoardId: int, sphereBoardId: int, isBuy: int (!= 0), status: int, unlockMasuIds: [int],
#    getDatetime: "YYYY-MM-DD HH:MM:SS"}
# and UserSphere::parse keeps them in a map keyed by sphereBoardId. SceneSphereBoardSelect::initSphereBoardList
# lists ONLY master boards present in that map (filtered by board type for the coin mode), so a board the server
# never sends cannot be opened. Type-2 boards are listed with a Jewel price until isBuy != 0 (the tap opens
# openBoardBuyDialog -> /user/sphere/buy). status 3 = completed (ConnectingSphere::get_user_data; every other
# value means "not finished"; 1 / 2 are our own new / in progress).
# The board grid is sphereArray.spCol0..4 (5 x 9 cells): 1..998 are node ("masu") numbers n, whose cost and reward
# are sphereMasu.<field>[n - 1]; >= 999 are paths / decorations. Node 23 is not on the grid: it is the
# completion reward (SphereUI::openPopUpIncentiveComp shows masu index 22 once every grid node is open).
SPHERE_NEW, SPHERE_STARTED, SPHERE_COMPLETE = 1, 2, 3
SPHERE_COMPLETE_MASU = 23
# board type (sphere.type) -> User column of the coin it costs (SceneSphereBoardSelect / ConnectingSphere read
# UserPoint +24 spherePoint for types 1/2, +80 colosseumSpherePoint for 3, +72 stageSpherePoint for 4 and
# +76 raidSpherePoint for 5; TextData 103400001/2/3/27 Avatar / Coliseum / Event / Raid Coins)
SPHERE_COIN = {1: "sphere_point", 2: "sphere_point", 3: "colosseum_sphere_point", 4: "stage_sphere_point",
               5: "raid_sphere_point"}
SPHERE_BUY_TYPE = 2    # boards bought with Jewels (sphere.price)

_SPHERE = _ARRAY = _MASU = None


def _sphere_tables():
    global _SPHERE, _ARRAY, _MASU
    if _SPHERE is None:
        _SPHERE = {r["sphereBoardId"]: r for r in MASTER_JSON_DATA.get("sphere") or []}
        _ARRAY = {r["arryId"]: r for r in MASTER_JSON_DATA.get("sphereArray") or []}
        _MASU = {r["masuId"]: r for r in MASTER_JSON_DATA.get("sphereMasu") or []}
    return _SPHERE, _ARRAY, _MASU


def sphere_row(board_id):
    return _sphere_tables()[0].get(board_id)


def sphere_masu(row):
    """The sphereMasu row (node costs / rewards) of a board."""
    return _sphere_tables()[2].get(row.get("masuId")) if row else None


def sphere_nodes(row):
    """Node numbers placed on a board's grid (sphereArray spCol0..4 values 1..22)."""
    arr = _sphere_tables()[1].get(row.get("arryId")) if row else None
    nodes = set()
    for k in ("spCol0", "spCol1", "spCol2", "spCol3", "spCol4"):
        for v in (arr or {}).get(k) or []:
            if isinstance(v, int) and 1 <= v < SPHERE_COMPLETE_MASU:
                nodes.add(v)
    return nodes


def board_available(row, lux_rank, now):
    """sphere.openId: 1 always, 2 from Lux rank (player level) openParam, 3 between startDatetime and
    endDatetime (event / limited boards). Server rule, the client has no unlock logic of its own."""
    open_id = row.get("openId")
    if open_id == 1:
        return True
    if open_id == 2:
        return lux_rank >= row.get("openParam", 0)
    if open_id == 3:      # replayed yearly like the events they belong to (events.replay_window, GUESS E8)
        from .events import replay_window
        return replay_window(row.get("startDatetime"), row.get("endDatetime")) is not None
    return False


def new_sphere(st, row, bought):
    uid = max(int(st.get("next_sphere", 1)),
              max((s["userSphereBoardId"] for s in st["spheres"].values()), default=0) + 1)
    rec = {"userSphereBoardId": uid, "sphereBoardId": row["sphereBoardId"], "isBuy": 1 if bought else 0,
           "status": SPHERE_NEW, "unlockMasuIds": [], "getDatetime": _now()}
    st["next_sphere"] = uid + 1
    st["spheres"][str(row["sphereBoardId"])] = rec
    return rec


def sync_spheres(st, lux_rank, now=None):
    """Give every board the player qualifies for and does not own yet: the initItem category-25 boards, then
    each master board whose open rule passes. Jewel boards (type 2 with a price) arrive unbought. Returns the
    new records (the client flags them NEW when they come from /user/sphere/check)."""
    now = now or _now()
    st.setdefault("spheres", {})
    added = []
    for r in sorted(MASTER_JSON_DATA.get("initItem") or [], key=lambda r: r["id"]):
        row = sphere_row(r.get("itemId")) if r.get("category") == INIT_SPHERE else None
        if row and str(row["sphereBoardId"]) not in st["spheres"]:
            added.append(new_sphere(st, row, not needs_buying(row)))
    for bid, row in sorted(_sphere_tables()[0].items()):
        if str(bid) in st["spheres"] or row.get("type") not in SPHERE_COIN:
            continue
        if board_available(row, lux_rank, now):
            added.append(new_sphere(st, row, not needs_buying(row)))
    return added


# 2026-12-25 untested: new: reward board, announced by 57 (R2)
def grant_sphere(st, row):
    """A board given as a reward (bought). Only 9 reloads the client's boards, so it is also announced by the next
    /user/sphere/check (take_announced)."""
    rec = new_sphere(st, row, True)
    st.setdefault("sphere_announce", []).append(row["sphereBoardId"])
    return rec


# 2026-12-25 untested: new: reward boards for 57 (R2)
def take_announced(st):
    """The reward boards not announced yet (each once)."""
    return [st["spheres"][str(b)] for b in st.pop("sphere_announce", []) if str(b) in st.get("spheres", {})]


def needs_buying(row):
    """A Jewel board (type 2 with a price) is given unbought: listed with its price until /user/sphere/buy.
    (initItem category 25 also lists the 1.1.3 Jewel boards 2500002-2500009, i.e. every player sees them.)"""
    return row.get("type") == SPHERE_BUY_TYPE and row.get("price", 0) > 0


def close_spheres(st, now=None):
    """Remove limited boards (openId 3) whose period is over, except Jewel boards already bought. Returns the
    removed sphereBoardIds (/user/sphere/check closeEventSphereBoardIds -> UserSphere::removeSphere)."""
    now = now or _now()
    closed = []
    everyone = {r.get("itemId") for r in MASTER_JSON_DATA.get("initItem") or [] if r.get("category") == INIT_SPHERE}
    for key, rec in list(st.get("spheres", {}).items()):
        row = sphere_row(rec["sphereBoardId"])
        if not row or row.get("openId") != 3 or rec["sphereBoardId"] in everyone or board_available(row, 0, now):
            continue    # (initItem boards are every player's: never closed, else they flip closed/new each check)
        if row.get("type") == SPHERE_BUY_TYPE and rec.get("isBuy"):
            continue
        del st["spheres"][key]
        closed.append(rec["sphereBoardId"])
    return closed


def sphere_list(st):
    return [dict(s, unlockMasuIds=list(s["unlockMasuIds"]))
            for s in sorted(st.get("spheres", {}).values(), key=lambda s: s["userSphereBoardId"])]
