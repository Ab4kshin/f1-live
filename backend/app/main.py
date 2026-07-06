import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .http_client import close_client
from .routers import favorites, live, prefs, results, schedule, standings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("f1live")

app = FastAPI(title="F1 Live API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup():
    init_db()
    logger.info("DB initialized. Mock live: %s", settings.use_mock_live)


@app.on_event("shutdown")
async def _shutdown():
    await close_client()


@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception):
    # Наружу — без стэктрейса; детали только в лог
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"error": "internal_error"})


@app.get("/api/health")
async def health():
    return {"status": "ok", "mock_live": settings.use_mock_live}


app.include_router(schedule.router)
app.include_router(results.router)
app.include_router(standings.router)
app.include_router(live.router)
app.include_router(prefs.router)
app.include_router(favorites.router)


# Serves the built frontend from the same origin when present; mounted last so it never shadows /api routes.
_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _DIST.is_dir() and (_DIST / "index.html").is_file():
    app.mount("/", StaticFiles(directory=str(_DIST), html=True), name="app")
    logger.info("Serving Mini App from %s", _DIST)
else:
    logger.warning(
        "frontend/dist not found at %s - serving API only. Run './f1live.sh serve' "
        "(or './f1live.sh build') to build it, then RESTART the backend.",
        _DIST,
    )

    @app.get("/")
    async def _needs_build():
        # Clear message instead of a cryptic {"detail":"Not Found"} at the root.
        return JSONResponse(
            status_code=503,
            content={
                "error": "frontend_not_built",
                "detail": (
                    "The Mini App has not been built yet. Run './f1live.sh serve' to "
                    "build frontend/dist, then restart the backend ('./f1live.sh dev')."
                ),
            },
        )
