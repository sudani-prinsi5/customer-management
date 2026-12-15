from app.models.user import User, UserRole
def test_register_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test User",
            "email": "testuser@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "testuser@example.com"
    assert data["role"] == "EMPLOYEE"
    assert "password_hash" not in data


def test_login_user(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Login User",
            "email": "loginuser@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "loginuser@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_with_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Wrong Password User",
            "email": "wrongpass@example.com",
            "password": "CorrectPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_duplicate_registration(client):
    user_data = {
        "name": "Duplicate User",
        "email": "duplicate@example.com",
        "password": "TestPassword123"
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=user_data
    )

    second_response = client.post(
        "/api/v1/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

def test_invalid_jwt_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_malformed_jwt_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer abc.def"}
    )

    assert response.status_code == 401


def test_expired_jwt_token(client):
    import jwt
    from datetime import datetime, timedelta, timezone
    from app.security import SECRET_KEY, ALGORITHM

    expired_token = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "role": "EMPLOYEE",
            "iat": datetime.now(timezone.utc) - timedelta(hours=2),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401

def test_public_registration_cannot_create_admin(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Fake Admin",
            "email": "fakeadmin@example.com",
            "password": "TestPassword123",
            "role": "ADMIN"
        }
    )

    assert response.status_code == 201
    assert response.json()["role"] == "EMPLOYEE"


def test_viewer_cannot_create_customer(client, db_session):
    from app.models.user import User, UserRole

    # Register a user
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Viewer User",
            "email": "viewer@example.com",
            "password": "TestPassword123"
        }
    )

    assert register_response.status_code == 201

    # Change the user's role in the testing database
    viewer = db_session.query(User).filter(
        User.email == "viewer@example.com"
    ).first()

    assert viewer is not None

    viewer.role = UserRole.VIEWER
    db_session.commit()

    # Login again to get a token with the VIEWER role
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "viewer@example.com",
            "password": "TestPassword123"
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Viewer attempts to create a customer
    response = client.post(
        "/api/v1/customers/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Test",
            "last_name": "Customer",
            "email": "customer@example.com",
            "phone": "9876543210"
        }
    )

    assert response.status_code == 403

def test_viewer_cannot_update_customer(client, db_session):
    from app.models.user import User, UserRole
    from app.models.customer import Customer, CustomerStatus

    # Register a viewer
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Viewer Update",
            "email": "viewerupdate@example.com",
            "password": "TestPassword123"
        }
    )

    viewer = db_session.query(User).filter(
        User.email == "viewerupdate@example.com"
    ).first()

    assert viewer is not None
    viewer.role = UserRole.VIEWER
    db_session.commit()

    # Create a customer directly in the testing database
    customer = Customer(
        first_name="Original",
        last_name="Customer",
        email="original@example.com",
        phone="9876543210",
        status=CustomerStatus.ACTIVE
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    # Login as viewer
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "viewerupdate@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Viewer attempts to update customer
    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Updated",
            "last_name": "Customer",
            "email": "original@example.com",
            "phone": "9876543210",
            "status": "ACTIVE"
        }
    )

    assert response.status_code == 403

def test_employee_can_update_assigned_customer(client, db_session):
    from app.models.user import User, UserRole
    from app.models.customer import Customer

    # Register employee
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee User",
            "email": "employee@example.com",
            "password": "TestPassword123"
        }
    )

    employee = db_session.query(User).filter(
        User.email == "employee@example.com"
    ).first()

    assert employee is not None
    assert employee.role == UserRole.EMPLOYEE

    # Create customer assigned to this employee
    customer = Customer(
        first_name="Assigned",
        last_name="Customer",
        email="assigned@example.com",
        phone="9876543210",
        status="ACTIVE",
        assigned_to_id=employee.id
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    # Login as employee
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Update assigned customer
    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Updated",
            "last_name": "Customer",
            "email": "assigned@example.com",
            "phone": "9876543210",
            "status": "ACTIVE"
        }
    )

    assert response.status_code == 200

def test_employee_cannot_update_other_employee_customer(client, db_session):
    from app.models.user import User
    from app.models.customer import Customer

    # Register first employee
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee One",
            "email": "employee1@example.com",
            "password": "TestPassword123"
        }
    )

    # Register second employee
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee Two",
            "email": "employee2@example.com",
            "password": "TestPassword123"
        }
    )

    employee1 = db_session.query(User).filter(
        User.email == "employee1@example.com"
    ).first()

    employee2 = db_session.query(User).filter(
        User.email == "employee2@example.com"
    ).first()

    assert employee1 is not None
    assert employee2 is not None

    # Assign customer to employee 2
    customer = Customer(
        first_name="Other",
        last_name="Customer",
        email="othercustomer@example.com",
        phone="9876543210",
        status="ACTIVE",
        assigned_to_id=employee2.id
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    # Login as employee 1
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee1@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Employee 1 attempts to update employee 2's customer
    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Unauthorized",
            "last_name": "Update",
            "email": "othercustomer@example.com",
            "phone": "9876543210",
            "status": "ACTIVE"
        }
    )

    assert response.status_code == 403


def test_employee_customer_access_is_limited_to_assigned_records(client, db_session):
    from app.models.customer import Customer
    from app.models.user import User

    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Scoped Employee",
            "email": "scoped.employee@example.com",
            "password": "TestPassword123",
        },
    )
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Other Employee",
            "email": "other.employee@example.com",
            "password": "TestPassword123",
        },
    )

    employee = db_session.query(User).filter(
        User.email == "scoped.employee@example.com"
    ).first()
    other_employee = db_session.query(User).filter(
        User.email == "other.employee@example.com"
    ).first()
    other_customer = Customer(
        first_name="Private",
        last_name="Record",
        email="private.record@example.com",
        phone="9876543210",
        status="ACTIVE",
        assigned_to_id=other_employee.id,
    )
    db_session.add(other_customer)
    db_session.commit()
    db_session.refresh(other_customer)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "scoped.employee@example.com",
            "password": "TestPassword123",
        },
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "first_name": "Assigned",
            "last_name": "Record",
            "email": "assigned.record@example.com",
            "phone": "9876543211",
        },
    )
    assert create_response.status_code == 201

    assigned_customer = db_session.query(Customer).filter(
        Customer.email == "assigned.record@example.com"
    ).first()
    assert assigned_customer.assigned_to_id == employee.id

    list_response = client.get("/api/v1/customers/search", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["pagination"]["total_records"] == 1

    own_record = client.get(
        f"/api/v1/customers/{assigned_customer.id}",
        headers=headers,
    )
    other_record = client.get(
        f"/api/v1/customers/{other_customer.id}",
        headers=headers,
    )
    assert own_record.status_code == 200
    assert other_record.status_code == 404

def test_admin_can_view_all_users(client, db_session):
    from app.models.user import User, UserRole

    # Register a user
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Admin Test",
            "email": "admintest@example.com",
            "password": "TestPassword123"
        }
    )

    # Promote user to ADMIN in testing database
    admin = db_session.query(User).filter(
        User.email == "admintest@example.com"
    ).first()

    assert admin is not None

    admin.role = UserRole.ADMIN
    db_session.commit()

    # Login again to get ADMIN token
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admintest@example.com",
            "password": "TestPassword123"
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # ADMIN views all users
    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_employee_cannot_view_all_users(client):
    # Register employee
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee Test",
            "email": "employeeview@example.com",
            "password": "TestPassword123"
        }
    )

    # Login as employee
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employeeview@example.com",
            "password": "TestPassword123"
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Employee tries to view all users
    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403

def test_employee_cannot_change_user_role(client, db_session):
    from app.models.user import User

    # Register employee who will try to change a role
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee Role",
            "email": "employeerole@example.com",
            "password": "TestPassword123"
        }
    )

    # Register target user
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Target User",
            "email": "targetrole@example.com",
            "password": "TestPassword123"
        }
    )

    target = db_session.query(User).filter(
        User.email == "targetrole@example.com"
    ).first()

    assert target is not None

    # Login as employee
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employeerole@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Employee tries to promote target user to ADMIN
    response = client.patch(
        f"/api/v1/users/{target.id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "ADMIN"}
    )

    assert response.status_code == 403

def test_employee_cannot_change_user_status(client, db_session):
    from app.models.user import User

    # Register employee
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee Status",
            "email": "employeestatus@example.com",
            "password": "TestPassword123"
        }
    )

    # Register target user
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Target Status",
            "email": "targetstatus@example.com",
            "password": "TestPassword123"
        }
    )

    target = db_session.query(User).filter(
        User.email == "targetstatus@example.com"
    ).first()

    assert target is not None

    # Login as employee
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employeestatus@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Employee tries to deactivate target user
    response = client.patch(
        f"/api/v1/users/{target.id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 403
#Inactive user cannot use an existing JWT

def test_inactive_user_existing_token_rejected(client, db_session):
    from app.models.user import User

    # Register employee
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Inactive Test",
            "email": "inactive@example.com",
            "password": "TestPassword123"
        }
    )

    # Login and get token
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "TestPassword123"
        }
    )

    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    # Deactivate user directly in test database
    user = db_session.query(User).filter(
        User.email == "inactive@example.com"
    ).first()

    assert user is not None

    user.is_active = False
    db_session.commit()

    # Try using the old token
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
#Test JWT with an incorrect signature

def test_bad_signature_jwt_token(client):
    from app.security import create_access_token
    from uuid import uuid4

    # Create a valid token using a fake user ID
    valid_token = create_access_token(
        user_id=uuid4(),
        role="EMPLOYEE"
    )

    # Change the signature so the token becomes invalid
    parts = valid_token.split(".")
    parts[2] = "invalidsignature"
    bad_token = ".".join(parts)

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {bad_token}"}
    )

    assert response.status_code == 401

def _create_admin_token_for_user_tests(client, db_session, email):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test Admin",
            "email": email,
            "password": "TestPassword123"
        }
    )

    admin = db_session.query(User).filter(
        User.email == email
    ).first()

    admin.role = UserRole.ADMIN
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_can_update_user_role(client, db_session):
    token = _create_admin_token_for_user_tests(
        client, db_session, "roleadmin@example.com"
    )

    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Role Test User",
            "email": "roletest@example.com",
            "password": "TestPassword123"
        }
    )

    user = db_session.query(User).filter(
        User.email == "roletest@example.com"
    ).first()

    response = client.patch(
        f"/api/v1/users/{user.id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "MANAGER"}
    )

    assert response.status_code == 200
    assert response.json()["role"] == "MANAGER"


def test_cannot_remove_last_active_admin(client, db_session):
    token = _create_admin_token_for_user_tests(
        client, db_session, "lastroleadmin@example.com"
    )

    admin = db_session.query(User).filter(
        User.email == "lastroleadmin@example.com"
    ).first()

    response = client.patch(
        f"/api/v1/users/{admin.id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "MANAGER"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot remove the last active administrator."
    )


def test_cannot_deactivate_last_active_admin(client, db_session):
    token = _create_admin_token_for_user_tests(
        client, db_session, "laststatusadmin@example.com"
    )

    admin = db_session.query(User).filter(
        User.email == "laststatusadmin@example.com"
    ).first()

    response = client.patch(
        f"/api/v1/users/{admin.id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot deactivate the last active administrator."
    )

def test_admin_can_get_user_by_id(client, db_session):
    token = _create_admin_token_for_user_tests(
        client, db_session, "getuseradmin@example.com"
    )

    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Details Test User",
            "email": "detailsuser@example.com",
            "password": "TestPassword123"
        }
    )

    user = db_session.query(User).filter(
        User.email == "detailsuser@example.com"
    ).first()

    response = client.get(
        f"/api/v1/users/{user.id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == "detailsuser@example.com"


def test_admin_can_deactivate_normal_user(client, db_session):
    token = _create_admin_token_for_user_tests(
        client, db_session, "statusadmin@example.com"
    )

    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Status Test User",
            "email": "statususer@example.com",
            "password": "TestPassword123"
        }
    )

    user = db_session.query(User).filter(
        User.email == "statususer@example.com"
    ).first()

    response = client.patch(
        f"/api/v1/users/{user.id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

def test_employee_cannot_list_users(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee User",
            "email": "employee_list@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee_list@example.com",
            "password": "TestPassword123"
        }
    )

    token = response.json()["access_token"]

    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_employee_cannot_get_user_by_id(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee Details",
            "email": "employee_details@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee_details@example.com",
            "password": "TestPassword123"
        }
    )

    token = response.json()["access_token"]

    response = client.get(
        "/api/v1/users/00000000-0000-0000-0000-000000000001",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_employee_cannot_deactivate_user(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Employee Status",
            "email": "employee_status@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee_status@example.com",
            "password": "TestPassword123"
        }
    )

    token = response.json()["access_token"]

    response = client.patch(
        "/api/v1/users/00000000-0000-0000-0000-000000000001/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 403

def test_manager_cannot_list_users(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Manager User",
            "email": "manager_list@example.com",
            "password": "TestPassword123"
        }
    )

    manager = db_session.query(User).filter(
        User.email == "manager_list@example.com"
    ).first()

    manager.role = UserRole.MANAGER
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager_list@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_viewer_cannot_list_users(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Viewer User",
            "email": "viewer_list@example.com",
            "password": "TestPassword123"
        }
    )

    viewer = db_session.query(User).filter(
        User.email == "viewer_list@example.com"
    ).first()

    viewer.role = UserRole.VIEWER
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "viewer_list@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
