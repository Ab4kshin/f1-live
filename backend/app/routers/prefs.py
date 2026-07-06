import logging
import time

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from ..db import get_conn
from ..ratelimit import rate_limit
from ..telegram import InitDataError, get_user_id

logger = logging.getLogger("f1live")

router = APIRouter(
    prefix="/api/prefs", tags=["prefs"], dependencies=[Depends(rate_limit)]
)


class TzBody(BaseModel):
    timezone: str
    lang: str | None = None


def _auth(init_data: str) -> int:
    try:
        return get_user_id(init_data)
    except InitDataError as e:
        # Log the concrete reason (empty / no hash / bad signature / no user id)
        # so 401s are debuggable instead of silent.
        logger.warning("initData auth failed: %s", e)
        raise HTTPException(status_code=401, detail="unauthorized")


@router.post("/timezone")
async def set_timezone(body: TzBody, x_telegram_init_data: str = Header(default="")):
    user_id = _auth(x_telegram_init_data)
    tz = body.timezone.strip()
    if not tz or len(tz) > 64 or "\n" in tz:
        raise HTTPException(status_code=400, detail="bad_timezone")
    conn = get_conn()
    existing = conn.execute(
        "SELECT lang FROM user_prefs WHERE user_id = ?", (user_id,)
    ).fetchone()
    lang = body.lang or (existing[0] if existing else "en")
    conn.execute(
        """INSERT INTO user_prefs(user_id, timezone, lang, updated_at)
           VALUES(?,?,?,?)
           ON CONFLICT(user_id) DO UPDATE SET timezone=excluded.timezone,
             lang=excluded.lang, updated_at=excluded.updated_at""",
        (user_id, tz, lang, time.time()),
    )
    conn.commit()
    return {"ok": True, "timezone": tz, "lang": lang}


@router.get("")
async def get_prefs(x_telegram_init_data: str = Header(default="")):
    user_id = _auth(x_telegram_init_data)
    conn = get_conn()
    row = conn.execute(
        "SELECT timezone, lang FROM user_prefs WHERE user_id = ?", (user_id,)
    ).fetchone()
    if not row:
        return {"timezone": "UTC", "lang": "en"}
    return {"timezone": row[0], "lang": row[1]}
