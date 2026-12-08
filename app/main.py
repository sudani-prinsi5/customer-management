
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db


app = FastAPI(
    title="Customer Management API",
    description="Customer Management REST API - Stage 1",
    version="1.0.0"
)


# API 1: Check application status
@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }


# API 2: Check database connection
# @app.get("/health/db")
# def database_health_check(db: Session = Depends(get_db)):

#     try:
#         db.execute(text("SELECT 1"))

#         return {
#             "status": "ok",
#             "database": "connected"
#         }

#     except SQLAlchemyError:
#         raise HTTPException(
#             status_code=503,
#             detail={
#                 "status": "error",
#                 "database": "disconnected"
#             }
#         )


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
