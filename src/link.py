"""Links between accounts: the Facebook account link / take-over (139-143) and the avatar link pincode (132-136).

New owner for this area (2026-12-25): no other module keeps link state.

Account link. Facebook is the only platform (platformType 1). A private server cannot ask Facebook who a token
belongs to, so the accessToken is an opaque credential: its hash is stored per account, 141 links it, 142 unlinks
it, and 143 moves the account that holds it onto the calling device (the client then clears its caches and logs in
again with the same device UUID). The buttons stay hidden unless functionFlags 0x200 / 0x10 are set.
linkPlatformId is derived from the credential (GUESS: LK1).

Avatar link. Player A issues a link number (133), player B enters it (134): both are paired, get the link rewards
(events.avatar_link_rewards, to the present box) and see MyPage's "linkage avatar" popup once (56
isChangeCoordinate). 136 reports {srcAccept, destAccept}: both true once paired (GUESS: LK2). The button stays
hidden unless functionFlags 0x08 is set.
"""
import hashlib
import random
from datetime import datetime
from typing import Optional

from .models import AccountLink, AvatarSync, User

FACEBOOK = 1


class LinkError(Exception):
    """A refusal; the message is shown to the player as-is."""


# --------------------------------------------------------------------------- account link (Facebook)
def _hash(token) -> str:
    return hashlib.sha256(str(token or "").encode("utf-8")).hexdigest()


def _platform_id(token_hash: str) -> str:
    return "fb" + token_hash[:16]


# 2026-12-25 new: the account's link, or None
def link_of(db, uid) -> Optional[AccountLink]:
    return db.get(AccountLink, uid)


# 2026-12-25 new: linkPlatformId for a profile ("" = not linked)
def platform_id(db, uid) -> str:
    row = link_of(db, uid)
    return row.link_platform_id if row else ""


# 2026-12-25 new: 140 linkInfos
def infos(db, uid) -> list:
    row = link_of(db, uid)
    return [{"platformType": row.platform_type, "linkPlatformId": row.link_platform_id}] if row else []


# 2026-12-25 new: 141 links a credential to the account
def link(db, user: User, token, platform_type) -> AccountLink:
    if int(platform_type or 0) != FACEBOOK or not token:
        raise LinkError("This account cannot be linked.")
    h = _hash(token)
    holder = db.query(AccountLink).filter(AccountLink.token_hash == h).first()
    if holder is not None and holder.user_id != user.id:
        raise LinkError("This account is already linked to another player.")
    row = link_of(db, user.id)
    if row is None:
        row = AccountLink(user_id=user.id)
        db.add(row)
    row.platform_type, row.token_hash, row.link_platform_id = FACEBOOK, h, _platform_id(h)
    db.flush()
    return row


# 2026-12-25 new: 142 removes the account's link
def unlink(db, user: User) -> bool:
    row = link_of(db, user.id)
    if row is None:
        return False
    db.delete(row)
    db.flush()
    return True


# 2026-12-25 new: 143 moves the linked account onto this device
def take_over(db, user: User, token, platform_type) -> User:
    """The device UUID of `user` now opens the account linked to the credential; `user`'s own account keeps its data
    but no device (its UUID gets a suffix, so the uniqueness of users.uuid holds at every step)."""
    if int(platform_type or 0) != FACEBOOK or not token:
        raise LinkError("No linked data was found.")
    holder = db.query(AccountLink).filter(AccountLink.token_hash == _hash(token)).first()
    target = db.get(User, holder.user_id) if holder else None
    if target is None:
        raise LinkError("No linked data was found.")
    if target.id == user.id:
        return target
    device = user.uuid
    user.uuid = f"{device}#replaced-{user.id}-{int(datetime.utcnow().timestamp())}"
    db.flush()
    target.uuid = device
    db.flush()
    return target


# 2026-12-25 new: 139 the accounts linked to these platform ids
def linked_users(db, platform_ids, platform_type) -> list:
    if int(platform_type or 0) != FACEBOOK:
        return []
    ids = [str(p) for p in platform_ids or [] if p]
    if not ids:
        return []
    return [row.user_id for row in db.query(AccountLink).filter(AccountLink.link_platform_id.in_(ids)).all()]


# --------------------------------------------------------------------------- avatar link (pincode)
PIN_DIGITS = 8


def _sync(db, uid, create=False) -> Optional[AvatarSync]:
    row = db.get(AvatarSync, uid)
    if row is None and create:
        row = AvatarSync(user_id=uid, partner_id=0)
        db.add(row)
    return row


# 2026-12-25 new: 136 / 132 -> (srcAccept, destAccept)
def sync_status(db, uid) -> tuple:
    row = _sync(db, uid)
    paired = bool(row and row.partner_id)
    return paired, paired


# 2026-12-25 new: 133 the player's link number (issued once, then the same)
def issue_pin(db, uid) -> str:
    row = _sync(db, uid, create=True)
    if not row.pin_code:
        while True:
            code = "".join(random.choice("0123456789") for _ in range(PIN_DIGITS))
            if db.query(AvatarSync).filter(AvatarSync.pin_code == code).first() is None:
                break
        row.pin_code = code
        db.flush()
    return row.pin_code


# 2026-12-25 new: 134 pairs the player with the owner of a link number; returns the partner's id
def enter_pin(db, uid, code) -> int:
    code = str(code or "").strip()
    owner = db.query(AvatarSync).filter(AvatarSync.pin_code == code).first() if code else None
    if owner is None:
        raise LinkError("This number is not valid.")
    if owner.user_id == uid:
        raise LinkError("You cannot enter your own number.")
    me = _sync(db, uid, create=True)
    if me.partner_id or owner.partner_id:
        raise LinkError("This link has already been completed.")
    now = datetime.utcnow()
    me.partner_id, owner.partner_id = owner.user_id, uid
    me.linked_at = owner.linked_at = now
    db.flush()
    return owner.user_id


# 2026-12-25 new: 135 ends a pairing on both sides
def drop_pin(db, uid) -> None:
    me = _sync(db, uid)
    if me is None:
        return
    partner = _sync(db, me.partner_id) if me.partner_id else None
    if partner is not None and partner.partner_id == uid:
        partner.partner_id, partner.linked_at = 0, None
    me.partner_id, me.linked_at, me.pin_code = 0, None, None
    db.flush()
