from fastapi import APIRouter
from fastapi import Depends, Query
from sqlalchemy.orm import Session
from uuid import UUID

from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.user import UserRole
from app.permissions import require_roles
from app.schemas.audit_log import AuditLogResponse

router = APIRouter(
    prefix="/api/v1/audit-logs",
    tags=["Audit Logs"]
)
#allow admin user only view audit logs, with pagination
@router.get("/", response_model=list[AuditLogResponse])
def get_audit_logs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(UserRole.ADMIN))
):
    audit_logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return audit_logs 