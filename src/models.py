from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    create_engine,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
    validates,
)


class Base(DeclarativeBase):
    pass


# 2026-12-25 untested: new: int32-safe cap for points
POINT_CAP = 999_999_999


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    uuid: Mapped[str] = mapped_column(String, unique=True, index=True)
    native_user_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    user_name: Mapped[str] = mapped_column(String, default="Player")
    gender: Mapped[int] = mapped_column(Integer, default=0)
    comment: Mapped[str] = mapped_column(String, default="")
    platform_id: Mapped[int] = mapped_column(Integer, default=2)
    device_type: Mapped[int] = mapped_column(Integer, default=2)
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    money: Mapped[int] = mapped_column(Integer, default=0)
    lux: Mapped[int] = mapped_column(Integer, default=0)
    total_lux: Mapped[int] = mapped_column(Integer, default=0)
    free_stone: Mapped[int] = mapped_column(Integer, default=300)
    pay_stone: Mapped[int] = mapped_column(Integer, default=0)
    ap: Mapped[int] = mapped_column(Integer, default=16)
    max_ap: Mapped[int] = mapped_column(Integer, default=16)
    hp: Mapped[int] = mapped_column(Integer, default=3000)
    max_hp: Mapped[int] = mapped_column(Integer, default=3000)
    base_hp: Mapped[int] = mapped_column(Integer, default=3000)
    attack: Mapped[int] = mapped_column(Integer, default=0)
    defense: Mapped[int] = mapped_column(Integer, default=0)
    max_deck_cost: Mapped[int] = mapped_column(Integer, default=74)   # unused: see deck_cost_prize
    max_medal: Mapped[int] = mapped_column(Integer, default=50)     # misc 102: starting medal box (GUESS: M1)
    lux_rank: Mapped[int] = mapped_column(Integer, default=0)
    lux_get_ratio: Mapped[int] = mapped_column(Integer, default=100)
    mvp_count: Mapped[int] = mapped_column(Integer, default=0)
    last_clear_stage_id: Mapped[int] = mapped_column(Integer, default=0)
    equip_coordinate_no: Mapped[int] = mapped_column(Integer, default=0)
    title_left_id: Mapped[int] = mapped_column(Integer, default=0)
    title_right_id: Mapped[int] = mapped_column(Integer, default=0)
    title_plate_id: Mapped[int] = mapped_column(Integer, default=0)
    continue_login_count: Mapped[int] = mapped_column(Integer, default=0)
    union_id: Mapped[int] = mapped_column(Integer, default=0)
    hair_parts_id: Mapped[int] = mapped_column(Integer, default=40001)
    hair_color_parts_id: Mapped[int] = mapped_column(Integer, default=0)
    face_parts_id: Mapped[int] = mapped_column(Integer, default=20001)
    body_parts_id: Mapped[int] = mapped_column(Integer, default=30001)
    skin_parts_id: Mapped[int] = mapped_column(Integer, default=0)
    accessories_parts_ids: Mapped[str] = mapped_column(String, default="")
    is_guilt: Mapped[bool] = mapped_column(Boolean, default=False)
    tutorial_done: Mapped[bool] = mapped_column(Boolean, default=False)
    tutorial_stage_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    tutorial_progression: Mapped[int] = mapped_column(Integer, default=0)
    tutorial_phase: Mapped[int] = mapped_column(Integer, default=50)
    current_stage_id: Mapped[int] = mapped_column(Integer, default=0)
    # reward point balances (reward types 6 friend, 10 raid, 14/15/16/17 avatar/event/raid/coliseum coins,
    # 9 HP prize; 8 attack prize goes to `attack`)
    kizuna_point: Mapped[int] = mapped_column(Integer, default=0)
    raid_point: Mapped[int] = mapped_column(Integer, default=0)
    sphere_point: Mapped[int] = mapped_column(Integer, default=0)
    stage_sphere_point: Mapped[int] = mapped_column(Integer, default=0)
    raid_sphere_point: Mapped[int] = mapped_column(Integer, default=0)
    colosseum_sphere_point: Mapped[int] = mapped_column(Integer, default=0)
    hp_prize: Mapped[int] = mapped_column(Integer, default=0)
    deck_cost_prize: Mapped[int] = mapped_column(Integer, default=0)   # Avatar Board deck-cost nodes
    # permanent Max AP bonus from Avatar Board nodes (sphereMasu rewardSelect 21); Max HP nodes go to hp_prize
    ap_prize: Mapped[int] = mapped_column(Integer, default=0)
    # profile "Play Style": chosen time slots 1..6 (comma list, up to 3) and Hardcore/Core/Casual
    play_timezones: Mapped[str] = mapped_column(String, default="")
    play_frequently: Mapped[int] = mapped_column(Integer, default=0)
    # 2026-12-25 new: birthday from the tutorial's birthday screen (62 step 1) or 40, "YYYY-MM"; "" = unknown
    birthday: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    sessions: Mapped[list["Session"]] = relationship(back_populates="user")

    # UserPoint / UserStone read these as int32 (IsInt): one value past 2^31 - 1 fails every reply that carries it.
    # The cap is the 9 digits the client's counters show (GUESS: P2).
    # 2026-12-25 untested: new: caps money/Jewels/points/coins
    @validates("money", "free_stone", "pay_stone", "kizuna_point", "raid_point", "sphere_point", "stage_sphere_point",
               "raid_sphere_point", "colosseum_sphere_point")
    def _cap_points(self, key, value):
        return min(value, POINT_CAP) if value is not None else value
    medals: Mapped[list["UserMedal"]] = relationship(back_populates="user")
    keyblades: Mapped[list["UserKeyblade"]] = relationship(back_populates="user")
    materials: Mapped[list["UserMaterial"]] = relationship(back_populates="user")


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    session_id: Mapped[str] = mapped_column(String, unique=True)
    security_key: Mapped[bytes] = mapped_column(LargeBinary(32))
    native_token: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_active_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    user: Mapped["User"] = relationship(back_populates="sessions")


class UserMedal(Base):
    __tablename__ = "user_medals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    medal_id: Mapped[int] = mapped_column(Integer)
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    attack_upper: Mapped[int] = mapped_column(Integer, default=0)
    defense_upper: Mapped[int] = mapped_column(Integer, default=0)
    burst_upper: Mapped[int] = mapped_column(Integer, default=0)
    lock: Mapped[bool] = mapped_column(Boolean, default=False)
    upper_cost: Mapped[int] = mapped_column(Integer, default=0)
    guilt_factor: Mapped[int] = mapped_column(Integer, default=0)
    skill_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="medals")


class UserKeyblade(Base):
    __tablename__ = "user_keyblades"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    keyblade_id: Mapped[int] = mapped_column(Integer)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(back_populates="keyblades")


class UserMaterial(Base):
    __tablename__ = "user_materials"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    material_id: Mapped[int] = mapped_column(Integer)
    number: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped["User"] = relationship(back_populates="materials")


class UserState(Base):
    """Per-user game inventory/progress as one JSON document (medals, keyblades + decks, materials, stage
    clears). See state.py. A separate table so existing DBs pick it up via create_all (no migration)."""
    __tablename__ = "user_state"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    data: Mapped[str] = mapped_column(String, default="{}")


# 2026-12-25 untested: new: persistent last reply for resends
class LastReply(Base):
    """The last reply sent to each player, for the client's resend of the same request (same ruv) after an error
    dialog: answered from here instead of running twice, also across a server restart. Written in the request's
    own commit (app.py)."""
    __tablename__ = "last_replies"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    action: Mapped[int] = mapped_column(Integer)
    ruv: Mapped[str] = mapped_column(String)
    status: Mapped[int] = mapped_column(Integer, default=200)
    body: Mapped[str] = mapped_column(String)


# --------------------------------------------------------------------------- account links (link.py)
# 2026-12-25 new: a social-network login linked to an account (Facebook only: platformType 1)
class AccountLink(Base):
    """One link per account. Invariant: a credential (token_hash, unique) belongs to one account at most."""
    __tablename__ = "account_links"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    platform_type: Mapped[int] = mapped_column(Integer, default=1)
    token_hash: Mapped[str] = mapped_column(String, unique=True, index=True)
    link_platform_id: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# 2026-12-25 new: the avatar link pairing (pincode, actions 132-136)
class AvatarSync(Base):
    """A player's link number and partner. Invariants: pin_code unique; partner_id set on both sides or neither."""
    __tablename__ = "avatar_syncs"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    pin_code: Mapped[Optional[str]] = mapped_column(String, unique=True, nullable=True)
    partner_id: Mapped[int] = mapped_column(Integer, default=0)
    linked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


# --------------------------------------------------------------------------- multiplayer (party.py)
# New tables, picked up by create_all on start (no migration).

class Party(Base):
    """A party (guild). Party::init needs every field; ids are u64 on the wire."""
    __tablename__ = "parties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    union_id: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str] = mapped_column(String, default="")
    message: Mapped[str] = mapped_column(String, default="")
    play_style: Mapped[int] = mapped_column(Integer, default=0)
    agree_type: Mapped[int] = mapped_column(Integer, default=0)
    leader_user_id: Mapped[int] = mapped_column(Integer, default=0)
    admin_ids: Mapped[str] = mapped_column(String, default="")          # comma list of user ids
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    leader_appoint_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    newcomer_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PartyMember(Base):
    __tablename__ = "party_members"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)   # one party per user
    party_id: Mapped[int] = mapped_column(ForeignKey("parties.id"))
    join_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    flag_first_reward: Mapped[int] = mapped_column(Integer, default=0)


class PartyApplication(Base):
    """A player asking to join a party (partyApplicantId). status: 0 pending, 1 agreed, 2 rejected, 3 cancelled."""
    __tablename__ = "party_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer)
    party_id: Mapped[int] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(String, default="")
    status: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    agreed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class PartyOffer(Base):
    """A party inviting a player (partyOfferId). status as PartyApplication."""
    __tablename__ = "party_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer)
    party_id: Mapped[int] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(String, default="")
    status: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    agreed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class LuxLedger(Base):
    """Every Lux gain with its time, union and party: the Lux / party / union rankings sum it per period."""
    __tablename__ = "lux_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    union_id: Mapped[int] = mapped_column(Integer, default=0)
    party_id: Mapped[int] = mapped_column(Integer, default=0)
    lux: Mapped[int] = mapped_column(Integer, default=0)
    at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class Raid(Base):
    """A raid boss, shared with the discoverer's party (raid.py). `data` is the boss record as JSON:
    {raidId, stageId, settingId, enemyId, level, useAp, hp[], maxHp[], end, status}."""
    __tablename__ = "raids"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    discoverer_id: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[int] = mapped_column(Integer, default=3)
    data: Mapped[str] = mapped_column(String, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class RaidParticipant(Base):
    """A player who fought a raid: total damage, and whether their reward was handed out."""
    __tablename__ = "raid_participants"

    raid_id: Mapped[int] = mapped_column(ForeignKey("raids.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    damage: Mapped[int] = mapped_column(Integer, default=0)
    rewarded: Mapped[bool] = mapped_column(Boolean, default=False)


class RankingPeriod(Base):
    """A closed ranking period (ranking.py): one row per category and period, so each closes exactly once."""
    __tablename__ = "ranking_periods"

    category: Mapped[int] = mapped_column(Integer, primary_key=True)
    period: Mapped[int] = mapped_column(Integer, primary_key=True)
    ranking_id: Mapped[int] = mapped_column(Integer, default=0)
    closed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ChatMessage(Base):
    """A party chat message (chat.py). number counts from 1 per chat (chatId = party id); status 1 = deleted."""
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(Integer, index=True)
    number: Mapped[int] = mapped_column(Integer)
    user_id: Mapped[int] = mapped_column(Integer)
    data: Mapped[str] = mapped_column(String(512), default="")
    status: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ChatRead(Base):
    """How far a player has read a chat (chatReadMessageNumber)."""
    __tablename__ = "chat_reads"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chat_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    read_number: Mapped[int] = mapped_column(Integer, default=0)


class ChatBlock(Base):
    """A player blocked in chat by another."""
    __tablename__ = "chat_blocks"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    blocked_user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


def get_engine(db_path: str = "khux.db"):
    return create_engine(f"sqlite:///{db_path}", echo=False)


def create_tables(engine):
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    if inspector.has_table("_meta"):
        with engine.connect() as conn:
            row = conn.execute(text("SELECT created_at FROM _meta LIMIT 1")).fetchone()
            if row:
                print(f"  DB created @ {row[0]}")
        Base.metadata.create_all(engine)    # adds tables introduced since (e.g. user_state)
        _migrate(engine, inspector)
    else:
        Base.metadata.create_all(engine)
        with engine.connect() as conn:
            conn.execute(text("CREATE TABLE IF NOT EXISTS _meta (created_at TEXT)"))
            now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(text(f"INSERT INTO _meta VALUES ('{now}')"))
            conn.commit()
            print(f"  Creating DB @ {now}")


def _migrate(engine, inspector):
    from sqlalchemy import text
    existing = {col["name"] for col in inspector.get_columns("users")}
    new_cols = {
        "hair_parts_id": "INTEGER DEFAULT 40001",
        "hair_color_parts_id": "INTEGER DEFAULT 0",
        "face_parts_id": "INTEGER DEFAULT 20001",
        "body_parts_id": "INTEGER DEFAULT 30001",
        "skin_parts_id": "INTEGER DEFAULT 0",
        "accessories_parts_ids": "VARCHAR DEFAULT ''",
        "tutorial_phase": "INTEGER DEFAULT 50",
        "kizuna_point": "INTEGER DEFAULT 0",
        "raid_point": "INTEGER DEFAULT 0",
        "sphere_point": "INTEGER DEFAULT 0",
        "stage_sphere_point": "INTEGER DEFAULT 0",
        "raid_sphere_point": "INTEGER DEFAULT 0",
        "colosseum_sphere_point": "INTEGER DEFAULT 0",
        "hp_prize": "INTEGER DEFAULT 0",
        "ap_prize": "INTEGER DEFAULT 0",
        "deck_cost_prize": "INTEGER DEFAULT 0",
        "play_timezones": "VARCHAR DEFAULT ''",
        "play_frequently": "INTEGER DEFAULT 0",
        "birthday": "VARCHAR DEFAULT ''",
    }
    added = []
    with engine.connect() as conn:
        for col, typedef in new_cols.items():
            if col not in existing:
                conn.execute(text(f"ALTER TABLE users ADD COLUMN {col} {typedef}"))
                added.append(col)
        if "deck_cost_prize" in added:
            # max_deck_cost was a fixed 74 plus Avatar Board deck-cost nodes; keep the nodes' part
            conn.execute(text("UPDATE users SET deck_cost_prize = MAX(0, COALESCE(max_deck_cost, 74) - 74)"))
        if added:
            conn.commit()
            print(f"  Migrated: added {', '.join(added)}")


def get_session(engine):
    return sessionmaker(bind=engine)


# ------------------------------------------------------------------------------------------- env overrides
# An environment variable named like a User column (upper case: MAX_MEDAL=1000000, LUX_RANK=...) overrides that
# value for every user as it is loaded. The override is not written back: without the variable the stored value
# comes back. The identity columns cannot be overridden.
import os as _os

from sqlalchemy import event as _event
from sqlalchemy.orm.attributes import set_committed_value as _set_committed

_NO_OVERRIDE = {"id", "uuid", "native_user_id"}


def _env_overrides():
    out = {}
    for col in User.__table__.columns:
        raw = _os.environ.get(col.name.upper())
        if raw is None or col.name in _NO_OVERRIDE:
            continue
        try:
            kind = col.type.python_type
        except NotImplementedError:
            continue
        if kind is bool:
            out[col.name] = raw.strip().lower() in ("1", "true", "yes", "on")
        elif kind in (int, float, str):
            out[col.name] = kind(raw)
    return out


_USER_OVERRIDES = _env_overrides()


@_event.listens_for(User, "load")
@_event.listens_for(User, "refresh")
def _apply_env_overrides(user, *_):
    for name, value in _USER_OVERRIDES.items():
        _set_committed(user, name, value)
