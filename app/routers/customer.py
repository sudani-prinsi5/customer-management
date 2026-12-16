
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_
from typing import Literal
from datetime import datetime, timezone
from app.database import get_db
from app.models.customer import Customer, CustomerSource, CustomerStatus 
from app.schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerPatch,
    CustomerListResponse
)
from app.schemas.customer import CustomerReassign
from app.models.user import User, UserRole
from app.permissions import require_roles
from app.utils.audit import create_audit_log
from app.models.company import Company
from uuid import UUID #get id use
#pagination
from math import ceil
from fastapi import BackgroundTasks
from app.utils.background_tasks import send_customer_notification
#matirx
from app.permissions import (
    require_customer_view,
    require_customer_create,
    require_customer_update,
    require_customer_restore,
)
from app.models.user import UserRole
from app.models.company import Company
router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customers"]
)


def _scope_customers_to_user(query, current_user):
    if current_user.role == UserRole.EMPLOYEE:
        query = query.filter(Customer.assigned_to_id == current_user.id)
    return query


# POST - Create Customer
# @router.post(
#     "",
#     response_model=CustomerResponse,
    
#     status_code=status.HTTP_201_CREATED
# )
# def create_customer(
#     customer_data: CustomerCreate,
#     current_user=Depends(require_customer_create),
#     db: Session = Depends(get_db)
# ):

#     # Convert validated data into dictionary
#     customer_dict = customer_data.model_dump()

#     # Normalize email
#     customer_dict["email"] = str(
#         customer_data.email
#     ).lower()

#     # Create customer object
#     if current_user.role == UserRole.EMPLOYEE:
#         customer_dict["assigned_to_id"] = current_user.id

#     new_customer = Customer(**customer_dict)

#     try:
#         # Add customer to database
#         db.add(new_customer)

#         # Save changes
#         db.commit()

#         # Get generated database values
#         db.refresh(new_customer)

#         return new_customer

#     except IntegrityError:
#         # Undo failed database transaction
#         db.rollback()

#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="A customer with this email already exists."
#         )
# POST - Create Customer
@router.post(
    "",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def create_customer(
    customer_data: CustomerCreate,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_customer_create),
    db: Session = Depends(get_db)
):
    customer_dict = customer_data.model_dump()

    # Normalize email
    customer_dict["email"] = str(
        customer_data.email
    ).lower()
    # Automatically get company_id from company_name
    if customer_dict.get("company_name"):
        company = db.query(Company).filter(
            Company.name.ilike(
                customer_dict["company_name"].strip()
            )
        ).first()

        if company is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found."
            )

        customer_dict["company_id"] = company.id
    # Automatically assign employee
    if current_user.role == UserRole.EMPLOYEE:
        customer_dict["assigned_to_id"] = current_user.id

    new_customer = Customer(**customer_dict)

    try:
        db.add(new_customer)
        db.flush()

        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="CREATE",
            target_type="CUSTOMER",
            target_id=str(new_customer.id),
            after_data={
                "first_name": new_customer.first_name,
                "last_name": new_customer.last_name,
                "email": new_customer.email,
                "status": (
                    new_customer.status.value
                    if hasattr(new_customer.status, "value")
                    else new_customer.status
                )
            }
        )

        db.commit()
        background_tasks.add_task(
            send_customer_notification,
            new_customer.email
        )
        db.refresh(new_customer)

        return new_customer

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists."
        )
    except Exception:
        db.rollback()
        raise
# GET - All Customers with pagination, search, filters, and sorting

# @router.get(
#     "",
#     response_model=CustomerListResponse,
#     status_code=status.HTTP_200_OK
# )
@router.get(
    "/search",
    response_model=CustomerListResponse,
    status_code=status.HTTP_200_OK
)
def get_all_customers(
    page: int = 1,
    
    limit: int = 10,
    keyword: str | None = None,
    status_filter: CustomerStatus | None = Query(None, alias="status"),
    city: str | None = None,
    state: str | None = None,
    country: str | None = None,
    source_filter: CustomerSource | None = Query(None, alias="source"),
    company: str | None = None,
    sort_by: Literal[
        "first_name",
        "last_name",
        "created_at",
        "updated_at"
    ] = "created_at",
    order: Literal["asc", "desc"] = "asc",
    current_user=Depends(require_customer_view),
    db: Session = Depends(get_db)
):
    if page < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page must be greater than or equal to 1"
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100"
        )

    if keyword is not None:
        keyword = keyword.strip()
        if not keyword:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Search keyword cannot be empty"
            )

    query = db.query(Customer).filter(Customer.is_deleted.is_(False))
    query = _scope_customers_to_user(query, current_user)
    if keyword is not None:
        search_pattern = f"%{keyword}%"
        query = query.filter(
            or_(
                Customer.first_name.ilike(search_pattern),
                Customer.last_name.ilike(search_pattern),
                Customer.email.ilike(search_pattern),
                Customer.phone.ilike(search_pattern),
                Customer.company_name.ilike(search_pattern)
            )
        )

    if status_filter is not None:
        query = query.filter(Customer.status == status_filter)
    if city is not None:
        query = query.filter(Customer.city == city)
    if state is not None:
        query = query.filter(Customer.state == state)
    if country is not None:
        query = query.filter(Customer.country == country)
    if source_filter is not None:
        query = query.filter(Customer.source == source_filter)
    if company is not None:
        query = query.filter(Customer.company_name == company)

    total_records = query.count()
    sort_columns = {
        "first_name": Customer.first_name,
        "last_name": Customer.last_name,
        "created_at": Customer.created_at,
        "updated_at": Customer.updated_at
    }
    sort_column = sort_columns[sort_by]
    sort_expression = (
        sort_column.asc() if order == "asc" else sort_column.desc()
    )
    customers = (
        query.order_by(sort_expression)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "success": True,
        "data": customers,
        "pagination": {
            "page": page,
            "limit": limit,
            "total_records": total_records,
            "total_pages": ceil(total_records / limit)
        }
    }


#GET by ID

@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer_by_id(customer_id: UUID, current_user=Depends(require_customer_view),db: Session = Depends(get_db)):
    query = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    )
    customer = _scope_customers_to_user(query, current_user).first()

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
    current_user=Depends(require_customer_update),
    db: Session = Depends(get_db)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    if (
        current_user.role == UserRole.EMPLOYEE
        and customer.assigned_to_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update customers assigned to you.",
        )
    before_data = {
    "first_name": customer.first_name,
    "last_name": customer.last_name,
    "email": customer.email,
    "phone": customer.phone,
    "status": (
        customer.status.value
        if hasattr(customer.status, "value")
        else customer.status
    )
}
    update_data = customer_data.model_dump() #convert model into a plain Python dict
    update_data["email"] = str(customer_data.email).lower()

    for key, value in update_data.items():
        setattr(customer, key, value)

    try:
        after_data = {
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "email": customer.email,
            "phone": customer.phone,
            "status": (
                customer.status.value
                if hasattr(customer.status, "value")
                else customer.status
            )
        }

        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="UPDATE",
            target_type="CUSTOMER",
            target_id=str(customer.id),
            before_data=before_data,
            after_data=after_data
        )

        db.commit()
        db.refresh(customer)
        return customer
        

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists."
        )
    except Exception:
        db.rollback()
        raise
# #restore only ADMIN
# Restore customer - ADMIN only
@router.patch("/{customer_id}/restore", response_model=CustomerResponse)
def restore_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(require_customer_restore)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(True)
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deleted customer not found"
        )

    # Store previous data
    before_data = {
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "is_deleted": customer.is_deleted,
        "deleted_at": (
            customer.deleted_at.isoformat()
            if customer.deleted_at else None
        )
    }

    try:
        # Restore customer
        customer.is_deleted = False
        customer.deleted_at = None

        # Store audit log
        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="CUSTOMER_RESTORED",
            target_type="CUSTOMER",
            target_id=str(customer.id),
            before_data=before_data,
            after_data={
                "is_deleted": customer.is_deleted,
                "deleted_at": None
            }
        )

        db.commit()
        db.refresh(customer)

    except Exception:
        db.rollback()
        raise

    return customer
# @router.patch("/{customer_id}/restore", response_model=CustomerResponse)
# def restore_customer(
#     customer_id: UUID,
#     db: Session = Depends(get_db),
#     current_user=Depends(require_customer_restore)
# ):
#     customer = db.query(Customer).filter(
#         Customer.id == customer_id,
#         Customer.is_deleted == True
#     ).first()

#     if customer is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Deleted customer not found"
#         )
#     before_data = {
#         "first_name": customer.first_name,
#         "last_name": customer.last_name,
#         "email": customer.email,
#         "is_deleted": customer.is_deleted
#     }
#     customer.is_deleted = False
#     customer.deleted_at = None

#     create_audit_log(
#         db=db,
#         actor_user_id=current_user.id,
#         action="RESTORE",
#         target_type="CUSTOMER",
#         target_id=str(customer.id),
#         before_data=before_data,
#         after_data={
#             "is_deleted": customer.is_deleted,
#             "deleted_at": customer.deleted_at
#         }
#     )

#     db.commit()
#     db.refresh(customer)

#     return customer
@router.patch("/{customer_id}/assign")
def reassign_customer(
    customer_id: UUID,
    assignment_data: CustomerReassign,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER)
    )
):
    # Find customer
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted == False
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    # Find active employee
    employee = db.query(User).filter(
        User.id == assignment_data.assigned_to_id,
        User.is_active == True,
        User.role == UserRole.EMPLOYEE
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Active employee not found"
        )

    # Store old assignment
    old_assigned_to_id = customer.assigned_to_id

    # Avoid unnecessary audit records
    if old_assigned_to_id == employee.id:
        return {
            "success": True,
            "message": "Customer is already assigned to this employee"
        }

    try:
        # Update assignment
        customer.assigned_to_id = employee.id

        # Create audit log
        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="CUSTOMER_REASSIGNED",
            target_type="Customer",
            target_id=str(customer.id),
            before_data={
                "assigned_to_id": (
                    str(old_assigned_to_id)
                    if old_assigned_to_id else None
                )
            },
            after_data={
                "assigned_to_id": str(employee.id)
            }
        )

        db.commit()
        db.refresh(customer)

    except Exception:
        db.rollback()
        raise

    return {
        "success": True,
        "message": "Customer reassigned successfully",
        "data": {
            "customer_id": str(customer.id),
            "previous_assigned_to_id": (
                str(old_assigned_to_id)
                if old_assigned_to_id else None
            ),
            "assigned_to_id": str(customer.assigned_to_id)
        }
    }
#delete API

# @router.delete("/{customer_id}", status_code=status.HTTP_403_FORBIDDEN)
# def delete_customer(
#     customer_id: UUID,
#     current_user=Depends(require_customer_view),
# ):
#     raise HTTPException(
#         status_code=status.HTTP_403_FORBIDDEN,
#         detail="Direct customer deletion is not allowed.",
#     )
@router.delete("/{customer_id}", status_code=status.HTTP_200_OK)
def delete_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(require_customer_update)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    if (
        current_user.role == UserRole.EMPLOYEE
        and customer.assigned_to_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete customers assigned to you."
        )

    before_data = {
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "is_deleted": customer.is_deleted,
        "deleted_at": None
    }

    try:
        customer.is_deleted = True
        customer.deleted_at = datetime.now(timezone.utc)

        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="CUSTOMER_SOFT_DELETED",
            target_type="CUSTOMER",
            target_id=str(customer.id),
            before_data=before_data,
            after_data={
                "is_deleted": True,
                "deleted_at": customer.deleted_at.isoformat()
            }
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "success": True,
        "message": "Customer soft-deleted successfully"
    }
@router.patch("/{customer_id}/soft-delete", response_model=CustomerResponse)
def soft_delete_customer(
    customer_id: UUID,
    current_user=Depends(require_customer_update),
    db: Session = Depends(get_db)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    # EMPLOYEE can soft-delete only assigned customers
    if (
        current_user.role == UserRole.EMPLOYEE
        and customer.assigned_to_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete customers assigned to you."
        )

    before_data = {
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "is_deleted": customer.is_deleted
    }

    try:
        customer.is_deleted = True
        customer.deleted_at = datetime.now(timezone.utc)

        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="SOFT_DELETE",
            target_type="CUSTOMER",
            target_id=str(customer.id),
            before_data=before_data,
            after_data={
                "is_deleted": customer.is_deleted,
                "deleted_at": customer.deleted_at.isoformat()
            }
        )

        db.commit()
        db.refresh(customer)

    except Exception:
        db.rollback()
        raise

    return customer

@router.patch("/{customer_id}", response_model=CustomerResponse)
def update_customer_partial(
    customer_id: UUID,
    customer_data: CustomerPatch,
    db: Session = Depends(get_db),
    current_user=Depends(require_customer_update)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.is_deleted.is_(False)
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    if (
        current_user.role == UserRole.EMPLOYEE
        and customer.assigned_to_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only update assigned customers."
        )

    update_data = customer_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    # Check company exists if company_id is provided
    if update_data.get("company_id") is not None:
        company = db.query(Company).filter(
            Company.id == update_data["company_id"]
        ).first()

        if company is None:
            raise HTTPException(
                status_code=404,
                detail="Company not found"
            )

    before_data = {
        field: str(getattr(customer, field))
        if getattr(customer, field) is not None else None
        for field in update_data
    }

    try:
        for field, value in update_data.items():
            if isinstance(value, str):
                value = value.strip()

            setattr(customer, field, value)

        after_data = {
            field: str(getattr(customer, field))
            if getattr(customer, field) is not None else None
            for field in update_data
        }

        create_audit_log(
            db=db,
            actor_user_id=current_user.id,
            action="CUSTOMER_PARTIALLY_UPDATED",
            target_type="CUSTOMER",
            target_id=str(customer.id),
            before_data=before_data,
            after_data=after_data
        )

        db.commit()
        db.refresh(customer)

    except Exception:
        db.rollback()
        raise

    return customer
