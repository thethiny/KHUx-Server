"""
KHUx Private Server - Main FastAPI application.

Serves both the sqex-bridge.jp session handshake and the encrypted game API (plain HTTP; run.py starts it).
"""

import asyncio
import hashlib
import json
import logging
import os as _os_early
import re
import sys
import time
from base64 import b64encode
from contextlib import asynccontextmanager
from datetime import datetime

_env_file = _os_early.path.join(_os_early.path.dirname(_os_early.path.dirname(__file__)), ".env")
if _os_early.path.isfile(_env_file):
    with open(_env_file) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                _os_early.environ.setdefault(_k.strip(), _v.strip())

import os

from fastapi import Depends, FastAPI, Header, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session as DBSession
from starlette.responses import Response as StarletteResponse
from starlette.responses import StreamingResponse

logging.basicConfig(level=logging.INFO, stream=sys.stdout, force=True)
logger = logging.getLogger("khux")

from .bridge import bridge_login
from .crypto import decrypt_request, encrypt
from .handlers import (_resource_md5_cache, _resource_md5_ready, client_error, dispatch, new_day_pending, retryable,
                       session_timeout)
from .master import MASTER_JSON_DATA, MASTER_TABLE_NAMES, get_master_encrypted
from .models import LastReply, Session, User, create_tables, get_engine, get_session

# v1.0.1 path → action index (from server_api.json)
V1_PATH_MAP = {
    "/system/status": 0, "/user": 1, "/user/start": 2, "/user/detail": 3,
    "/user/profile": 4, "/user/chat": 5, "/user/stone": 6, "/user/shop": 7,
    "/user/birthday": 8, "/user/sphere": 9, "/user/keyblade": 10,
    "/user/skill": 11, "/user/item": 12, "/user/medal": 13,
    "/user/material": 14, "/user/album": 15, "/user/title": 16,
    "/user/support": 17, "/user/present": 18, "/user/avatar": 19,
    "/user/avatar/all": 20, "/user/avatar/parts": 21, "/payment/info": 22,
    "/system/need/url": 23, "/system/coppa": 24, "/system/master": 25,
    "/system/resource": 26, "/system/resourceEv": 27,
    "/system/information/list": 28, "/system/information/list/151203": 29,
    "/system/information/detail": 30, "/system/serialcode": 31,
    "/system/serialcode/campaign": 32, "/system/invitecode": 33,
    "/system/push/regist": 34, "/system/push/help": 35,
    "/user/update": 36, "/user/gender/update": 37,
    "/user/playstyle/update": 38, "/user/title/update": 39,
    "/user/birthday/create": 40, "/user/avatar/update": 41,
    "/user/sphere/update": 42, "/user/keyblade/update": 43,
    "/user/medal/lock": 44, "/user/support/update": 45,
    "/medal/skill/update": 46, "/user/present/receive": 47,
    "/user/material/sell": 48, "/user/medal/sell": 49, "/skill/sell": 50,
    "/keyblade/burst/max": 51, "/keyblade/enhance": 52,
    "/user/medal/enhance": 53, "/user/medal/evolve": 54,
    "/skill/evolve": 55, "/mypage": 56,
    "/user/sphere/check": 57, "/login/token": 58, "/login": 59,
    "/login/bonus": 60, "/tutorial/user/create": 61,
    "/tutorial/progress": 62, "/tutorial/clear": 63,
    "/tutorial/status": 64, "/shop/medal/max": 66,
    "/shop/ap/recover": 67, "/user/sphere/buy": 68,
    "/union/change": 69, "/gacha/list": 70, "/gacha/draw": 71,
    "/purchase/prepare": 72, "/purchase/finish": 73,
    "/party/create": 74, "/party/update": 75, "/party/notice": 76,
    "/party/login": 77, "/party": 78, "/party/leave": 79,
    "/party/member/list": 80, "/party/search/active": 81,
    "/party/application/160310": 82, "/party/application/list": 83,
    "/party/application/cancel": 84, "/party/applicant/list": 85,
    "/party/applicant/agree": 86, "/party/applicant/reject": 87,
    "/party/leader/change": 88, "/party/admin/appoint": 89,
    "/party/admin/dismiss": 90, "/party/member/expel": 91,
    "/party/invite/search": 92, "/party/invite/offer/160310": 93,
    "/party/invite/list": 94, "/party/invite/cancel": 95,
    "/party/offer/list": 96, "/party/offer/agree": 97,
    "/party/offer/reject": 98, "/stage": 99, "/stage/160310": 100,
    "/stage/event": 101, "/stage/support/list": 102,
    "/stage/start": 103, "/stage/retire": 104, "/stage/continue": 105,
    "/stage/clear": 106, "/raid": 107, "/raid/list": 108,
    "/raid/reward": 109, "/raid/reward/151101": 110,
    "/raid/member": 111, "/raid/start": 112, "/raid/clear": 113,
    "/colosseum": 114, "/colosseum/reward/list": 115,
    "/colosseum/start": 116, "/colosseum/retire": 117,
    "/colosseum/clear": 118,
    "/ranking/weekly/user": 119, "/ranking/monthly/user": 120,
    "/ranking/weekly/user/own": 121, "/ranking/monthly/user/own": 122,
    "/ranking/lux": 123, "/ranking/lux/own": 124,
    "/ranking/party": 125, "/ranking/party/own": 126,
    "/ranking/colosseum": 127, "/ranking/colosseum/own": 128,
    "/ranking/parade": 129, "/ranking/reward/check": 130,
    "/campaign": 131, "/campaign/pincode": 132,
    "/campaign/pincode/status": 136, "/user/option": 137,
    "/user/option/update": 138, "/link/members": 139,
    "/user/link": 140, "/system/uuid": 143,
    "/user/album/challenge/update": 144,
}

# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------

SUPERSEDED_GRACE_S = 6 * 3600     # how long the session a re-login replaced stays usable

engine = get_engine()
SessionLocal = get_session(engine)


def get_db():
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Lifespan (startup/shutdown)
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB tables on startup."""
    create_tables(engine)
    yield


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(title="KHUx Private Server", lifespan=lifespan)

_KHUX_DATA = os.environ["KHUX_DATA_DIR"]
MASTER_DATA_DIR = os.path.join(_KHUX_DATA, "m")
_START_TIME = time.strftime("%Y-%m-%d %H:%M:%S")


@app.get("/internal-healthcheck")
async def healthcheck():
    return {
        "status": "ok",
        "started": _START_TIME,
        "md5_ready": _resource_md5_ready.is_set(),
        "md5_cached": len(_resource_md5_cache),
    }


@app.middleware("http")
async def log_response_headers(request: Request, call_next):
    response = await call_next(request)
    ct = response.headers.get("content-type", "NONE")
    logger.info("    [HEADER] %s %s -> content-type=%s", request.method, request.url.path, ct)
    return response

# ---------------------------------------------------------------------------
# Bridge endpoint (sqex-bridge.jp session handshake)
# ---------------------------------------------------------------------------


@app.post("/bridge/{path:path}")
@app.post("/bridge")
async def bridge_endpoint(request: Request, db: DBSession = Depends(get_db)):
    logger.info(">>> BRIDGE request: %s %s", request.method, request.url)
    result = await bridge_login(request, db)
    logger.info("<<< BRIDGE response: %s", result)
    return result


@app.put("/system/status")
@app.post("/system/status")
async def system_status(request: Request):
    """
    v1.0.1+: System status check. Client sends appSignature (MD5 hash),
    expects JSON with maintenance flag and an encrypted server URL.
    The server field is AES-encrypted with key = MD5(result + current).
    """
    body = await request.body()
    logger.info(">>> SYSTEM STATUS: %s", body)

    current_version = "1.0.1"
    server_url = "http://api.sp.kingdomhearts.com"

    # From decompiled code (libcocos2dcpp_0003.c lines 1150-1185):
    #   key_input = systemStatusUpdateResult + current  ("SoRaRiKuKaiRi" + "1.0.1")
    #   md5_hex = MD5(key_input) as hex string (32 chars = 0x20 bytes)
    #   Cipher::Cipher uses this 32-byte hex string directly as AES-256-CBC key
    md5_hex = hashlib.md5(("SoRaRiKuKaiRi" + current_version).encode()).hexdigest()
    aes_key = md5_hex.encode("ascii")  # 32 bytes (hex chars, not raw digest)
    encrypted_server = b64encode(encrypt(server_url.encode("utf-8"), aes_key)).decode("ascii")

    # The status callback checks: if (*(_DWORD *)(operator[]("maintenance") + 12))
    # In rapidjson, offset+12 is the type/flags field:
    #   kNullType=0, kFalseType=1, kTrueType=2, kObjectType=3, kNumberType=5/6
    # So JSON false (type=1) is truthy! JSON null (type=0) is falsy.
    # Integer 0 has kNumberType at offset+12 (nonzero) — also truthy.
    # Only null (type=0) or absent field works. Use 0 since the client
    # accesses it unconditionally (absent would crash), but actually
    # rapidjson operator[] returns a null ref for missing keys (type=0).
    # Safest: omit the field entirely — rapidjson returns kNullType(0) for missing keys.
    return {
        "appStatus": {
            "mode": "",
            "current": current_version,
            "server": encrypted_server,
        },
    }


@app.get("/login/token")
async def login_token(request: Request):
    """
    v1.0.1 action 58 (GET /login/token): Pre-session login token request.
    Returns the bridge URL so the client can create a session.
    Called BEFORE session exists — no X-Sqex-Hole-Nsid header yet.
    """
    logger.info(">>> LOGIN TOKEN: %s %s", request.method, request.url)
    return {
        "url": "http://api.sp.kingdomhearts.com/bridge",
        "nativeToken": "server-issued-token",
    }


from .information import mount_static, router as html_router
app.include_router(html_router)
from . import chat as _chat              # party chat service (/chatsvc), its own REST protocol
_chat._get_db = get_db
app.include_router(_chat.router)
mount_static(app)


@app.get("/")
@app.post("/")
async def root_endpoint(request: Request):
    body = await request.body()
    logger.info(">>> ROOT request: %s %s body=%s", request.method, request.url, body[:200])
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


V1_METHOD_OVERRIDES = {
    ("/tutorial/status", "PUT"): 65,
    ("/user/link", "PUT"): 141,
    ("/user/link", "DELETE"): 142,
    ("/campaign/pincode", "POST"): 133,
    ("/campaign/pincode", "PUT"): 134,
    ("/campaign/pincode", "DELETE"): 135,
}


def _resolve_action_id(request_path: str, method: str = "GET") -> int:
    """Map a URL path + method to an action ID."""
    clean = "/" + request_path.strip("/") if not request_path.startswith("/") else request_path
    override = V1_METHOD_OVERRIDES.get((clean, method.upper()))
    if override is not None:
        return override
    return V1_PATH_MAP.get(clean, -1)


# ---------------------------------------------------------------------------
# Game API endpoint
# ---------------------------------------------------------------------------


# 2026-12-25 untested: DELETE route, sessionTO on bad session/decrypt, exception handler, persistent replay, isNewDayPeriod, 26 waits off-loop
@app.api_route("/login/{path:path}", methods=["POST"])
@app.api_route("/login", methods=["POST"])
@app.api_route("/system/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/user/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
@app.api_route("/user", methods=["GET", "POST", "PUT"])
@app.api_route("/medal/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/skill/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/keyblade/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/mypage", methods=["GET", "POST"])
@app.api_route("/stage/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/stage", methods=["GET", "POST"])
@app.api_route("/raid/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/raid", methods=["GET", "POST"])
@app.api_route("/colosseum/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/colosseum", methods=["GET", "POST"])
@app.api_route("/ranking/{path:path}", methods=["GET", "POST"])
@app.api_route("/campaign/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
@app.api_route("/campaign", methods=["GET", "POST"])
@app.api_route("/gacha/{path:path}", methods=["GET", "POST"])
@app.api_route("/party/{path:path}", methods=["GET", "POST", "PUT"])
@app.api_route("/party", methods=["GET", "POST"])
@app.api_route("/shop/{path:path}", methods=["GET", "POST"])
@app.api_route("/union/{path:path}", methods=["GET", "POST"])
@app.api_route("/purchase/{path:path}", methods=["GET", "POST"])
@app.api_route("/payment/{path:path}", methods=["GET", "POST"])
@app.api_route("/link/{path:path}", methods=["GET", "POST"])
@app.api_route("/tutorial/{path:path}", methods=["GET", "POST", "PUT"])
async def game_api(
    request: Request,
    path: str = "",
    db: DBSession = Depends(get_db),
    x_sqex_hole_nsid: str = Header(None, alias="X-Sqex-Hole-Nsid"),
):
    """
    Game API endpoint. Handles both v1.0.1 (GET/POST with path-based routing)
    and v5.0.1 (POST /user/* with encrypted body).
    """
    full_path = request.url.path
    logger.info(">>> GAME API: %s %s nsid=%s", request.method, full_path, x_sqex_hole_nsid)

    if not x_sqex_hole_nsid:
        logger.warning("!!! No session ID header")
        return _reply(session_timeout())

    session = (
        db.query(Session)
        .filter(
            Session.session_id == x_sqex_hole_nsid,
            Session.is_active == True,
        )
        .first()
    )
    if session is None:
        # Right after a re-login the client can still send the previous nsid (seen on POST /user/keyblade/update
        # and PUT /tutorial/status after a relaunch), encrypted with that old session's key. Accept only the
        # session the current one replaced, and only for a while; older ones stay dead.
        old = db.query(Session).filter(Session.session_id == x_sqex_hole_nsid).first()
        if old is not None:
            newer = (db.query(Session).filter(Session.user_id == old.user_id, Session.created_at > old.created_at)
                     .order_by(Session.created_at).all())
            if len(newer) == 1 and (datetime.utcnow() - newer[0].created_at).total_seconds() < SUPERSEDED_GRACE_S:
                session = old
                logger.info("    superseded nsid %s accepted", x_sqex_hole_nsid)
    user = db.query(User).filter(User.id == session.user_id).first() if session is not None else None
    if user is None:
        # the client keeps its nsid and key and never logs in again by itself: send it to the title, whose login
        # makes a new session (a plain-text 401 has no ret and is re-sent forever)
        logger.warning("!!! Unknown session %s", x_sqex_hole_nsid)
        return _reply(session_timeout())

    session.last_active_at = datetime.utcnow()

    body = await request.body()
    body_str = body.decode("utf-8")
    if not body_str and "v=" in (request.url.query or ""):
        # GET requests carry the same encrypted v=<...> in the query string (eventCategory, getDetail, ...)
        body_str = request.url.query
    logger.info("    raw_body(%d): %s", len(body_str), body_str[:300])

    # The client always encrypts its parameters once it has a session (no plaintext fallback): a body that
    # does not decrypt is refused rather than run with empty parameters. Only a new handshake heals a key
    # mismatch, so the client is sent back to the title.
    action_id = _resolve_action_id(full_path, request.method)
    payload = {}
    if body_str:
        try:
            payload = decrypt_request(body_str, session.security_key)
            logger.info("    decrypted OK: %s", str(payload)[:300])
        except Exception as e:
            logger.warning("    decrypt failed (action %d): %s", action_id, e)
            db.commit()
            return _reply(session_timeout(user))
    logger.info("    action_id=%d payload_keys=%s", action_id, list(payload.keys()) if payload else [])

    if action_id == 26:      # its MD5s come from the startup hashing thread: wait for it off the event loop
        await asyncio.to_thread(_resource_md5_ready.wait)

    # The client resends a failed request after its error dialog with the same random "ruv" (and
    # X-Sqex-Hole-Retry: 1); it gets the first answer again instead of running twice (a draw, a purchase, a clear).
    ruv = payload.get("ruv") if isinstance(payload, dict) else None
    last = db.get(LastReply, user.id)
    if ruv is not None and last is not None and last.action == action_id and last.ruv == str(ruv):
        logger.info("<<< Replayed action=%d (same ruv %s)", action_id, ruv)
        resp_json, http_status = last.body, last.status
    else:
        keep = True
        try:
            response_data = dispatch(action_id, payload, user, db)
        except Exception:
            logger.exception("!!! action %d failed", action_id)
            db.rollback()
            response_data, keep = client_error(action_id, payload, user, "Something went wrong. Please try again."), False
        http_status = response_data.pop("__http_status", 200)    # build_error: the client shows ret.error
        if http_status != 200 and retryable(action_id, payload):
            logger.warning("!!! action %d is retryable: error %r sent as a return to the title", action_id,
                           response_data["ret"].get("error"))
            response_data, http_status, keep = session_timeout(user), 200, False
        if response_data["ret"].get("sessionTO"):
            keep = False
        elif action_id not in (59, 61) and new_day_pending(user, db):
            response_data["ret"]["isNewDayPeriod"] = 1
        resp_json = json.dumps(response_data, separators=(",", ":"))
        logger.info("<<< Response action=%d: %s", action_id, resp_json[:4000])
        if keep and ruv is not None:
            if last is None:
                last = LastReply(user_id=user.id)
                db.add(last)
            last.action, last.ruv, last.status, last.body = action_id, str(ruv), http_status, resp_json

    db.commit()
    return _reply_raw(resp_json, http_status)


# 2026-12-25 untested: new: JSON reply helper
def _reply(data: dict, status: int = 200):
    return _reply_raw(json.dumps(data, separators=(",", ":")), status)


# 2026-12-25 untested: new: raw JSON reply helper
def _reply_raw(resp_json: str, status: int = 200):
    resp_bytes = resp_json.encode("utf-8")
    return StarletteResponse(
        content=resp_bytes,
        status_code=status,
        media_type="application/json",
        headers={"Content-Length": str(len(resp_bytes))},
    )


@app.get("/event/banner/{name}")
async def event_banner(name: str):
    """Event banner images (evStage.bannerUrl points here; the originals on cache.sqex-bridge.jp are gone)."""
    from .events import banner_png
    try:
        eid = int(name.split(".")[0])
    except ValueError:
        return Response(status_code=404)
    return Response(content=banner_png(eid), media_type="image/png")


@app.get("/banner/gacha/{name}")
async def gacha_banner(name: str):
    from .gacha import banner_png
    try:
        png = banner_png(int(name.split(".")[0]))
    except ValueError:
        png = None
    return Response(content=png, media_type="image/png") if png else Response(status_code=404)


@app.get("/data/master/{filename}")
async def serve_master_data(filename: str):
    match = re.match(r'm(\d+)\.jpg', filename)
    if match:
        idx = int(match.group(1))
        if idx < len(MASTER_TABLE_NAMES):
            table_name = MASTER_TABLE_NAMES[idx]
            b64_data, md5_hex = get_master_encrypted(table_name)
            entries = len(MASTER_JSON_DATA.get(table_name, []))
            logger.info(">>> SERVING MASTER (encrypted): %s (%s, %d entries, %d bytes)",
                        filename, table_name, entries, len(b64_data))
            return Response(content=b64_data, media_type="application/octet-stream")
    logger.warning("!!! MASTER NOT FOUND: %s", filename)
    return Response(content=b"", status_code=404)


RESOURCE_DIR = os.path.join(_KHUX_DATA, "R")

_REPO_DIR = os.getenv("KHUX_REPO_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), ".."))
_RESOURCE_PATHS = {
    "misc.mp4": os.path.join(_KHUX_DATA, "misc.mp4"),
    "misc.png": os.path.join(_REPO_DIR, "validate_data", "misc.png"),
    "test.mp4": os.path.join(_KHUX_DATA, "test.mp4"),
    "test.png": os.path.join(_KHUX_DATA, "test.png"),
}


RESOURCE_CHUNK_SIZE = 250 * 1024 * 1024  # 250MB


@app.get("/data/resource/{filename}")
async def serve_resource_data(filename: str, offset: int = 0, size: int = 0):
    if filename in _RESOURCE_PATHS:
        filepath = _RESOURCE_PATHS[filename]
    else:
        # a plain file name inside RESOURCE_DIR only: no separators, drive letters or "..", which on Windows
        # would let os.path.join reach any file on the host
        filepath = os.path.realpath(os.path.join(RESOURCE_DIR, filename))
        if any(c in filename for c in "/\\:") or ".." in filename or \
                os.path.dirname(filepath) != os.path.realpath(RESOURCE_DIR):
            logger.warning("!!! RESOURCE REFUSED: %r", filename)
            return Response(status_code=404)
    if not os.path.exists(filepath):
        logger.warning("!!! RESOURCE NOT FOUND: %s", filename)
        return Response(status_code=404)
    file_size = os.path.getsize(filepath)
    if size > 0 and offset >= 0:
        end = min(offset + size, file_size)
        logger.info(">>> SERVING RESOURCE CHUNK: %s [%d-%d] (%d bytes)",
                     filename, offset, end, end - offset)

        def _stream():
            with open(filepath, "rb") as f:
                f.seek(offset)
                remaining = end - offset
                while remaining > 0:
                    chunk = f.read(min(1 << 20, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    yield chunk

        return StreamingResponse(_stream(), media_type="application/octet-stream",
                                 headers={"Content-Length": str(end - offset)})
    logger.info(">>> SERVING RESOURCE: %s (%d bytes)", filename, file_size)
    return FileResponse(filepath, media_type="application/octet-stream")


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
async def catch_all(request: Request, path: str = ""):
    body = await request.body()
    logger.warning("!!! UNMATCHED %s /%s body=%s", request.method, path, body[:500])
    # Inline to avoid circular import (handlers → master → crypto, app → handlers)
    from .handlers import build_response
    return build_response()
