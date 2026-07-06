import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from .config import settings

_hits: dict[str, deque] = defaultdict(deque)


async def rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = 60.0
    dq = _hits[ip]
    while dq and dq[0] < now - window:
        dq.popleft()
    if len(dq) >= settings.rate_limit_per_min:
        raise HTTPException(status_code=429, detail="rate_limited")
    dq.append(now)
