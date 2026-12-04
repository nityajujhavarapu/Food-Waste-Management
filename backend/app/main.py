from pathlib import Path
import threading
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.database import Base, engine
from app import models  # noqa: F401
from app.routes import admin, auth, dashboard, donations, matching, notifications, requests
from app.database import SessionLocal
from app.services.expiry import expire_donations

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Intelligent Food Waste Management API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(dashboard.router)
app.mount("/uploads", StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "uploads")), name="uploads")
app.include_router(donations.router)
app.include_router(requests.router)
app.include_router(matching.router)
app.include_router(notifications.router)
app.include_router(admin.router)


def _expiry_worker():
    db = SessionLocal()
    try:
        expire_donations(db)
    except Exception:
        db.rollback()
    finally:
        db.close()
    while True:
        time.sleep(max(60, settings.expiry_check_interval_minutes * 60))
        db = SessionLocal()
        try:
            expire_donations(db)
        except Exception:
            db.rollback()
        finally:
            db.close()


_expiry_thread = threading.Thread(target=_expiry_worker, name="foodloop-expiry-monitor", daemon=True)
_expiry_thread.start()


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}
