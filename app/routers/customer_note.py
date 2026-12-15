from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.customer import Customer
from app.models.customer_note import CustomerNote
from app.permissions import require_customer_view, require_customer_update
from app.models.user import UserRole
from app.schemas.customer_note import (
    CustomerNoteCreate,
    CustomerNoteResponse
)

router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customer Notes"]
)


def get_accessible_customer(customer_id, current_user, db):
    query = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    )

    if current_user.role == UserRole.EMPLOYEE:
        query = query.filter(
            Customer.assigned_to_id == current_user.id
        )

    customer = query.first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    return customer


# POST - Create Customer Note
@router.post(
    "/{customer_id}/notes",
    response_model=CustomerNoteResponse,
    status_code=status.HTTP_201_CREATED
)
def create_customer_note(
    customer_id: UUID,
    note_data: CustomerNoteCreate,
    current_user=Depends(require_customer_update),
    db: Session = Depends(get_db)
):
    customer = get_accessible_customer(
        customer_id, current_user, db
    )

    new_note = CustomerNote(
        customer_id=customer.id,
        note=note_data.note,
        created_by=current_user.id
    )

    db.add(new_note)
    db.commit()
    db.refresh(new_note)

    return new_note


# GET - Customer Notes
@router.get(
    "/{customer_id}/notes",
    response_model=list[CustomerNoteResponse]
)
def get_customer_notes(
    customer_id: UUID,
    current_user=Depends(require_customer_view),
    db: Session = Depends(get_db)
):
    customer = get_accessible_customer(
        customer_id, current_user, db
    )

    return (
        db.query(CustomerNote)
        .filter(CustomerNote.customer_id == customer.id)
        .order_by(CustomerNote.created_at.desc())
        .all()
    )