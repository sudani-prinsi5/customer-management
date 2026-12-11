
from typing import Callable

from fastapi import Depends, HTTPException, status

from app.models.user import User, UserRole
from app.routers.auth import get_current_user


def require_roles(*allowed_roles: UserRole) -> Callable:
    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )

        return current_user

    return role_checker


# Customer permissions
require_customer_create = require_roles(
    UserRole.ADMIN,
    UserRole.MANAGER,
    UserRole.EMPLOYEE,
)

require_customer_update = require_roles(
    UserRole.ADMIN,
    UserRole.MANAGER,
    UserRole.EMPLOYEE,
)

# Restore soft-deleted customers
require_customer_restore = require_roles(UserRole.ADMIN)

# User management and role management
require_user_management = require_roles(UserRole.ADMIN)

# Audit logs
require_all_audit_logs = require_roles(UserRole.ADMIN)

require_scoped_audit_logs = require_roles(
    UserRole.ADMIN,
    UserRole.MANAGER,
)
# View permitted customers – all four roles
require_customer_view = require_roles(
    UserRole.ADMIN,
    UserRole.MANAGER,
    UserRole.EMPLOYEE,
    UserRole.VIEWER,
)