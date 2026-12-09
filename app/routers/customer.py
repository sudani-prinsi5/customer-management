
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate, CustomerResponse


from uuid import UUID #get id use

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

#GET API- ALL Customers

@router.get("", response_model=list[CustomerResponse], status_code=status.HTTP_200_OK)
def get_all_customers(db: Session = Depends(get_db)):
    customers = db.query(Customer).all()
    return customers
#GET by ID

@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer_by_id(customer_id: UUID, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    return customer

#PUT update customer

@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: UUID,
    customer_data: CustomerUpdate,
    db: Session = Depends(get_db)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    update_data = customer_data.model_dump()
    update_data["email"] = str(customer_data.email).lower()

    for key, value in update_data.items():
        setattr(customer, key, value)

    try:
        db.commit()
        db.refresh(customer)
        return customer

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists."
        )

#delete API

@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: UUID,
    db: Session = Depends(get_db)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    db.delete(customer)
    db.commit()

    return None
