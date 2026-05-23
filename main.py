import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base
from app.routers import users, auth, offers, candidatures, upload, dashboard, evaluations, profiles, interview_evaluations, google_calendar_oauth

# Import all models so SQLAlchemy registers them before create_all
from app.models import offer, user, profile, permission  # noqa: F401
from app.models import interview_evaluation as interview_evaluation_model  # noqa: F401

app = FastAPI(title="HR Management Backend")

# create tables
Base.metadata.create_all(bind=engine)

# CORS configuration
# NOTE: You cannot combine allow_credentials=True with a wildcard origin ("*").
# Browsers will refuse to store cookies on responses with
# 'Access-Control-Allow-Origin: *' + 'Access-Control-Allow-Credentials: true'.
# List every explicit frontend origin here instead.
origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://frontend:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(auth.router)
app.include_router(offers.router)
app.include_router(candidatures.router)
app.include_router(upload.router)
app.include_router(dashboard.router)
app.include_router(evaluations.router)
app.include_router(profiles.router)
app.include_router(interview_evaluations.router)
app.include_router(google_calendar_oauth.router, prefix="/api/v1")

# Serve uploaded files
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

@app.get("/")
def read_root():
    return {"message": "Welcome to HR Management Backend"}
