from fastapi import FastAPI

from app.database import check_database_connection


app = FastAPI(title="AI Recruitment System")


@app.get("/health")
def health_check():
    database_status = check_database_connection()

    return {
        "status": "ok",
        "database": "connected" if database_status else "disconnected",
    }