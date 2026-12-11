#admin
#GET /api/v1/users only read ADMIN

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.permissions import require_user_management

from uuid import UUID
from fastapi import HTTPException
from app.models.user import User, UserRole
from app.schemas.auth import UserResponse, UserRoleUpdate, UserStatusUpdate
from sqlalchemy import func


router = APIRouter(
    prefix="/api/v1/users",
    tags=["User Management"]
)


@router.get("/", response_model=list[UserResponse])
def get_all_users(
    db: Session = Depends(get_db),
    current_user=Depends(require_user_management)
):
    users = db.query(User).order_by(User.created_at.desc()).all()

    return users
@router.get("/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(require_user_management)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


@router.patch("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: UUID,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_user_management)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Prevent removing the last active ADMIN
    if (
        user.role == UserRole.ADMIN
        and user.is_active
        and role_data.role != UserRole.ADMIN
    ):
        active_admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.is_active == True
        ).count()

        if active_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot remove the last active administrator."
            )

    user.role = role_data.role

    db.commit()
    db.refresh(user)

    return user

@router.patch("/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: UUID,
    status_data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_user_management)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Prevent deactivating the last active ADMIN
    if (
        user.role == UserRole.ADMIN
        and user.is_active
        and status_data.is_active is False
    ):
        active_admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.is_active == True
        ).count()

        if active_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate the last active administrator."
            )

    user.is_active = status_data.is_active

    db.commit()
    db.refresh(user)

    return user
