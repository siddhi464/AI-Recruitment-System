from fastapi import FastAPI

from app.api.v1.candidates import router as candidates_router
from app.api.v1.health import router as health_router
from app.database import check_database_connection
from app.api.v1.resumes import router as resumes_router

app = FastAPI(title="AI Recruitment System")

app.include_router(
    health_router,
    prefix="/api/v1",
)

app.include_router(
    candidates_router,
    prefix="/api/v1",
)

app.include_router(
    resumes_router,
    prefix="/api/v1",
)

@app.get("/health")
def health_check():
    database_status = check_database_connection()

    return {
        "status": "ok",
        "database": "connected" if database_status else "disconnected",
    }

