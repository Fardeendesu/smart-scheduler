# config.py

from pydantic import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Hackathon Timetable API"
    DEBUG: bool = True
    FRONTEND_URL: str = "http://localhost:3000"  # Change this to your frontend URL

    class Config:
        env_file = ".env"

def get_settings():
    return Settings()
