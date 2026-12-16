
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.database import get_db
#Connect router with main.py
from app.routers.customer import router as customer_router
from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.company import router as company_router
from app.routers.customer_note import router as customer_note_router
from app.routers.customer_activity import router as customer_activity_router
from app.routers.audit_log import router as audit_log_router
from app.routers.customer_import import router as customer_import_router
from app.routers.customer_export import router as customer_export_router

app = FastAPI(
    title="Customer Management API",
    description="Customer Management REST API ",
    version="1.0.0"
)
app.include_router(customer_export_router)
app.include_router(customer_router)
# Auth API
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router)
app.include_router(company_router)
app.include_router(customer_note_router)
app.include_router(customer_activity_router)
app.include_router(audit_log_router)
app.include_router(customer_import_router)

# API 1: Check application status
@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }





# API 2: Check database connection
@app.get("/health/db")
def database_health_check(db: Session = Depends(get_db)):

    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "connected"
        }

    except SQLAlchemyError as e:
        print("DATABASE ERROR:", repr(e))

        raise HTTPException(
            status_code=503,
            detail={
                "status": "error",
                "database": "disconnected"
            }
        )
