import time

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from ..db import get_conn
from ..ratelimit import rate_limit
from ..telegram import InitDataError, get_user_id

router = APIRouter(
    prefix="/api/favorites", tags=["favorites"], dependencies=[Depends(rate_limit)]
)


class FavBody(BaseModel):
    kind: str  # 'driver' | 'constructor'
    ref_id: str


def _auth(init_data: str) -> int:
    try:
        return get_user_id(init_data)
    except InitDataError:
        raise HTTPException(status_code=401, detail="unauthorized")


@router.get("")
async def list_favorites(x_telegram_init_data: str = Header(default="")):
    user_id = _auth(x_telegram_init_data)
    conn = get_conn()
    rows = conn.execute(
        "SELECT kind, ref_id FROM favorites WHERE user_id = ?", (user_id,)
    ).fetchall()
    return {"favorites": [{"kind": r[0], "ref_id": r[1]} for r in rows]}


@router.post("")
async def add_favorite(body: FavBody, x_telegram_init_data: str = Header(default="")):
    user_id = _auth(x_telegram_init_data)
    if body.kind not in ("driver", "constructor"):
        raise HTTPException(status_code=400, detail="bad_kind")
    conn = get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO favorites(user_id, kind, ref_id, created_at) VALUES(?,?,?,?)",
        (user_id, body.kind, body.ref_id[:64], time.time()),
    )
    conn.commit()
    return {"ok": True}


@router.delete("")
async def remove_favorite(body: FavBody, x_telegram_init_data: str = Header(default="")):
    user_id = _auth(x_telegram_init_data)
    conn = get_conn()
    conn.execute(
        "DELETE FROM favorites WHERE user_id = ? AND kind = ? AND ref_id = ?",
        (user_id, body.kind, body.ref_id),
    )
    conn.commit()
    return {"ok": True}
