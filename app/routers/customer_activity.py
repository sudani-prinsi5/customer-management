from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.customer_activity import CustomerActivity
from app.models.customer import Customer
from app.models.user import UserRole
from app.permissions import require_customer_view
from app.schemas.customer_activity import CustomerActivityResponse

router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customer Activities"]
)


@router.get(
    "/{customer_id}/activities",
    response_model=list[CustomerActivityResponse]
)
def get_customer_activities(
    customer_id: UUID,
    current_user=Depends(require_customer_view),
    db: Session = Depends(get_db)
):
    query = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    )

    if current_user.role == UserRole.EMPLOYEE:
        query = query.filter(
            Customer.assigned_to_id == current_user.id
        )

    customer = query.first()

    from fastapi import HTTPException, status

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    return (
        db.query(CustomerActivity)
        .filter(CustomerActivity.customer_id == customer_id)
        .order_by(CustomerActivity.created_at.desc())
        .all()
    )