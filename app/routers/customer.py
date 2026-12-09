
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerResponse


router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customers"]
)


# POST - Create Customer
@router.post(
    "",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def create_customer(
    customer_data: CustomerCreate,
    db: Session = Depends(get_db)
):

    # Convert validated data into dictionary
    customer_dict = customer_data.model_dump()

    # Normalize email
    customer_dict["email"] = str(
        customer_data.email
    ).lower()

    # Create customer object
    new_customer = Customer(**customer_dict)

    try:
        # Add customer to database
        db.add(new_customer)

        # Save changes
        db.commit()

        # Get generated database values
        db.refresh(new_customer)

        return new_customer

    except IntegrityError:
        # Undo failed database transaction
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists."
        )
