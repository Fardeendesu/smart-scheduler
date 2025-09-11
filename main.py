from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.ui_router import router as ui_router
from routers.timetable_router import router as timetable_router

app = FastAPI(title="Goofy Gang Timetable App")

# Allow frontend (JS) to call backend API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins during dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ui_router, tags=["UI"])
app.include_router(timetable_router, prefix="/api/timetable", tags=["Timetable"])

@app.get("/health")
async def health_check():
    return {"status": "ok", "message": "Goofy Gang is live!"}
