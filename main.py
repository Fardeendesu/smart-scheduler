# main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from database import init_db

# Import routers (ensure __init__.py exists in routers/)
from routers import (
    timetable_router,
    users_router,
    teachers_router,
    students_router,
    predictions_router,
)

# Load app settings
settings = get_settings()

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    version="1.0.0",
    description="Backend API for scheduling, fallback handling, substitution logic, and predictions."
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],  # Secure origin from config
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup event (runs when app launches)
@app.on_event("startup")
def on_startup():
    init_db()  # Create tables if not exists

# Root route
@app.get("/")
def root():
    return {"message": f"Welcome to {settings.APP_NAME}!"}

# Include routers
app.include_router(timetable_router.router, prefix="/api/timetable", tags=["Timetable"])
app.include_router(users_router.router, prefix="/api/users", tags=["Users"])
app.include_router(teachers_router.router, prefix="/api/teachers", tags=["Teachers"])
app.include_router(students_router.router, prefix="/api/students", tags=["Students"])
app.include_router(predictions_router.router, prefix="/api/predictions", tags=["Predictions"])
