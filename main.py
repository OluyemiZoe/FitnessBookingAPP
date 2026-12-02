import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from bootstrap import ensure_admin, reminder_loop
from config import settings
from database import database
from dependencies import get_notifier
from exceptions import AppError, AuthenticationError
from routers.auth_router import router as auth_router
from routers.booking_router import router as booking_router
from routers.class_router import router as class_router
from routers.fitness_router import router as fitness_router
from routers.plan_router import router as plan_router
from routers.waitlist_router import router as waitlist_router
from routers.user_router import router as user_router

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.create_tables()
    ensure_admin(database, settings)

    reminders = None

    if settings.reminders_enabled:
        reminders = asyncio.create_task(
            reminder_loop(database, get_notifier(), settings.reminder_hours)
        )

    yield

    if reminders is not None:
        reminders.cancel()


app = FastAPI(
    title="Fitness Booking API",
    description=(
        "Backend for booking fitness classes. Log in with POST /login, then "
        "send the returned token as 'Authorization: Bearer <token>'."
    ),
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.exception_handler(AppError)
async def handle_app_error(request: Request, error: AppError):
    headers = None

    if isinstance(error, AuthenticationError):
        headers = {"WWW-Authenticate": "Bearer"}

    return JSONResponse(
        status_code=error.status_code,
        content={"detail": error.detail},
        headers=headers
    )


app.include_router(auth_router)
app.include_router(user_router)
app.include_router(class_router)
app.include_router(booking_router)
app.include_router(fitness_router)
app.include_router(plan_router)
app.include_router(waitlist_router)

# Uploaded profile pictures are served from /media/avatars/...
settings.media_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
