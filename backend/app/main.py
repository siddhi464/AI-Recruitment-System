from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from app.api.v1.screening import router as screening_router
from app.api.v1.candidates import router as candidates_router
from app.api.v1.health import router as health_router
from app.database import check_database_connection
from app.api.v1.resumes import router as resumes_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.job_applications import router as job_applications_router
from app.api.v1.matching import router as matching_router
from app.api.v1.auth import router as auth_router

app = FastAPI(title="AI Recruitment System")

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    for schema_def in schema.get("components", {}).get("schemas", {}).values():
        for prop in schema_def.get("properties", {}).values():
            if prop.get("contentMediaType") == "application/octet-stream":
                prop.pop("contentMediaType", None)
                prop["format"] = "binary"

            items = prop.get("items", {})
            if items.get("contentMediaType") == "application/octet-stream":
                items.pop("contentMediaType", None)
                items["format"] = "binary"

    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi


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

app.include_router(
    jobs_router,
    prefix="/api/v1",
)

app.include_router(
    job_applications_router,
    prefix="/api/v1",
)

app.include_router(
    matching_router,
    prefix="/api/v1",
)

app.include_router(
    screening_router,
    prefix="/api/v1",
)

app.include_router(
    auth_router,
    prefix="/api/v1",
)

@app.get("/health")
def health_check():
    database_status = check_database_connection()

    return {
        "status": "ok",
        "database": "connected" if database_status else "disconnected",
    }

