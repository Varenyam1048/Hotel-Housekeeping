from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import SessionLocal, create_tables
from app.errors import AppError, register_error_handlers
from app.routers.booking_events import router as booking_events_router
from app.routers.cleaners import router as cleaners_router
from app.routers.guest_requests import router as guest_requests_router
from app.routers.health import router as health_router
from app.routers.review_queue import router as review_queue_router
from app.routers.rooms import router as rooms_router
from app.routers.tasks import router as tasks_router
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    create_tables()
    with SessionLocal() as session:
        seed_if_empty(session)
    yield


settings = get_settings()
app = FastAPI(title="Hotel Housekeeping API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)
app.include_router(health_router, prefix="/api")
app.include_router(rooms_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(cleaners_router, prefix="/api")
app.include_router(guest_requests_router, prefix="/api")
app.include_router(review_queue_router, prefix="/api")
app.include_router(booking_events_router, prefix="/api")

# In production the built React app is copied to ../static and served from here,
# so one service hosts both the API and the board. Locally this folder does not exist.
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise AppError(404, "not_found", "Unknown API route.")
        file = (STATIC_DIR / path).resolve()
        if path and file.is_file() and file.is_relative_to(STATIC_DIR.resolve()):
            return FileResponse(file)
        return FileResponse(STATIC_DIR / "index.html")  # lets /rooms/101 and /review reload