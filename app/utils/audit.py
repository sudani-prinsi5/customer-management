from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create_audit_log(
    db: Session,
    actor_user_id,
    action: str,
    target_type: str,
    target_id: str,
    before_data: dict | None = None,
    after_data: dict | None = None
):
    audit_log = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        before_data=before_data,
        after_data=after_data
    )

    db.add(audit_log)
    return audit_log