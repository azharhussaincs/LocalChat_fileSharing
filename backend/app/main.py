from fastapi import FastAPI
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .core.config import settings
from .core.middleware import LANIsolationMiddleware
from .api import auth, users, files, chat
from .db.session import init_db, get_db
from .db.models import User, UserRole
from .core.security import get_password_hash
from sqlalchemy.orm import Session
import logging

logging.basicConfig(level=logging.INFO)

app = FastAPI(title=settings.PROJECT_NAME)
logger = logging.getLogger(__name__)

# LAN Isolation
app.add_middleware(LANIsolationMiddleware)

# CORS (Restrict to LAN)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to LAN IPs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(files.router, prefix="/api/files", tags=["files"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    try:
        raw_body = await request.body()
        body_text = raw_body.decode("utf-8") if raw_body else ""
    except Exception:
        body_text = "<unavailable>"

    logger.error(
        "Request validation failed: path=%s method=%s body=%s errors=%s",
        request.url.path,
        request.method,
        body_text,
        exc.errors(),
    )
    return JSONResponse(status_code=422, content={"detail": exc.errors()})

@app.on_event("startup")
def on_startup():
    init_db()
    # Create default admin if not exists
    db = next(get_db())
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            password_hash=get_password_hash("admin123"),
            role=UserRole.ADMIN
        )
        db.add(admin)
        db.commit()

@app.get("/")
def read_root():
    return {"status": "LAN Enterprise Platform Online"}
