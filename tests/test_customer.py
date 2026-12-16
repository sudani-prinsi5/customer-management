
from app.models.user import User, UserRole
from app.models.customer import Customer
import logging
from unittest.mock import patch
from app.utils import background_tasks
# Helper: Create ADMIN and get token
def get_admin_token(client, db_session, email):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Customer Test Admin",
            "email": email,
            "password": "TestPassword123"
        }
    )

    admin = db_session.query(User).filter(
        User.email == email
    ).first()

    assert admin is not None

    admin.role = UserRole.ADMIN
    db_session.commit()

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "TestPassword123"
        }
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


# Helper: Create test customers
def create_test_customers(db_session):
    customers = [
        Customer(
            first_name="Amit",
            last_name="Patel",
            email="amit.test@example.com",
            phone="9876543210",
            city="Ahmedabad",
            status="ACTIVE"
        ),
        Customer(
            first_name="Rahul",
            last_name="Shah",
            email="rahul.test@example.com",
            phone="9876543211",
            city="Surat",
            status="ACTIVE"
        ),
        Customer(
            first_name="Neha",
            last_name="Desai",
            email="neha.test@example.com",
            phone="9876543212",
            city="Ahmedabad",
            status="ACTIVE"
        )
    ]

    db_session.add_all(customers)
    db_session.commit()


# 1. Test customer pagination
def test_customer_pagination(client, db_session):
    token = get_admin_token(
        client, db_session, "admin1@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?page=1&limit=2",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["success"] is True
    assert len(result["data"]) == 2
    assert result["pagination"]["page"] == 1
    assert result["pagination"]["limit"] == 2
    assert result["pagination"]["total_records"] == 3
    assert result["pagination"]["total_pages"] == 2


# 2. Test invalid page
def test_customer_pagination_invalid_page(client, db_session):
    token = get_admin_token(
        client, db_session, "admin2@example.com"
    )

    response = client.get(
        "/api/v1/customers/search?page=0&limit=10",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400


# 3. Test invalid limit
def test_customer_pagination_invalid_limit(client, db_session):
    token = get_admin_token(
        client, db_session, "admin3@example.com"
    )

    response = client.get(
        "/api/v1/customers/search?page=1&limit=101",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400


# 4. Test empty search keyword
def test_customer_empty_search_keyword(client, db_session):
    token = get_admin_token(
        client, db_session, "admin4@example.com"
    )

    response = client.get(
        "/api/v1/customers/search?keyword=%20%20",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400


# 5. Test customer search
def test_customer_search(client, db_session):
    token = get_admin_token(
        client, db_session, "admin5@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=Amit",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["pagination"]["total_records"] == 1
    assert result["data"][0]["first_name"] == "Amit"


# 6. Test city filter
def test_customer_city_filter(client, db_session):
    token = get_admin_token(
        client, db_session, "admin6@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?city=Ahmedabad",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["pagination"]["total_records"] == 2

    for customer in result["data"]:
        assert customer["city"] == "Ahmedabad"


# 7. Test sorting by first name ascending
def test_customer_sorting_ascending(client, db_session):
    token = get_admin_token(
        client, db_session, "admin7@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?sort_by=first_name&order=asc",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    result = response.json()

    names = [
        customer["first_name"]
        for customer in result["data"]
    ]

    assert names == ["Amit", "Neha", "Rahul"]

def test_customer_update_with_put(client, db_session):
    token = get_admin_token(
        client, db_session, "patchadmin@example.com"
    )

    customer = Customer(
        first_name="Amit",
        last_name="Patel",
        email="amit.patch@example.com",
        phone="9876543210",
        city="Ahmedabad",
        status="ACTIVE"
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Rahul",
            "last_name": "Patel",
            "email": "amit.patch@example.com",
            "phone": "9876543210",
            "city": "Ahmedabad",
            "status": "ACTIVE"
        }
    )

    assert response.status_code == 200
    result = response.json()

    assert result["first_name"] == "Rahul"
    assert result["last_name"] == "Patel"
    assert result["email"] == "amit.patch@example.com"
    assert result["city"] == "Ahmedabad"

def test_customer_put_rejects_omitted_required_fields(client, db_session):
    token = get_admin_token(
        client, db_session, "patchomitadmin@example.com"
    )

    customer = Customer(
        first_name="Priya",
        last_name="Shah",
        email="priya.omit@example.com",
        phone="9876543210",
        city="Ahmedabad",
        status="ACTIVE"
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"city": "Surat"}
    )

    assert response.status_code == 422


def test_customer_put_explicit_null_required_field_rejected(client, db_session):
    token = get_admin_token(
        client, db_session, "patchnulladmin@example.com"
    )

    customer = Customer(
        first_name="Nisha",
        last_name="Patel",
        email="nisha.null@example.com",
        phone="9876543210",
        city="Ahmedabad",
        status="ACTIVE"
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": None,
            "last_name": "Patel",
            "email": "nisha.null@example.com",
            "phone": "9876543210",
            "city": "Ahmedabad",
            "status": "ACTIVE"
        }
    )

    assert response.status_code == 422
def test_customer_sorting_descending(client, db_session):
    token = get_admin_token(
        client, db_session, "sortdescadmin@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?sort_by=first_name&order=desc",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    names = [customer["first_name"] for customer in response.json()["data"]]

    assert names == ["Rahul", "Neha", "Amit"]
def test_customer_status_filter(client, db_session):
    token = get_admin_token(
        client, db_session, "statusfilteradmin@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?status=ACTIVE",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    for customer in response.json()["data"]:
        assert customer["status"] == "ACTIVE"
def test_customer_state_filter(client, db_session):
    token = get_admin_token(
        client, db_session, "statefilteradmin@example.com"
    )

    customer1 = Customer(
        first_name="Amit",
        last_name="Patel",
        email="amit.state@example.com",
        phone="9876543210",
        city="Ahmedabad",
        state="Gujarat",
        status="ACTIVE"
    )

    customer2 = Customer(
        first_name="Rahul",
        last_name="Shah",
        email="rahul.state@example.com",
        phone="9876543211",
        city="Mumbai",
        state="Maharashtra",
        status="ACTIVE"
    )

    db_session.add_all([customer1, customer2])
    db_session.commit()

    response = client.get(
        "/api/v1/customers/search?state=Gujarat",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["state"] == "Gujarat"
def test_customer_country_filter(client, db_session):
    token = get_admin_token(
        client, db_session, "countryfilteradmin@example.com"
    )

    customer1 = Customer(
        first_name="Amit",
        last_name="Patel",
        email="amit.country@example.com",
        phone="9876543210",
        country="India",
        status="ACTIVE"
    )

    customer2 = Customer(
        first_name="John",
        last_name="Smith",
        email="john.country@example.com",
        phone="9876543211",
        country="USA",
        status="ACTIVE"
    )

    db_session.add_all([customer1, customer2])
    db_session.commit()

    response = client.get(
        "/api/v1/customers/search?country=India",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["country"] == "India"


def test_customer_csv_import_accepts_blank_optional_company_id(client, db_session):
    token = get_admin_token(
        client, db_session, "csvimportadmin@example.com"
    )
    csv_content = (
        "first_name,last_name,email,phone,company_name,"
        "job_title,city,state,country,address,status,source\n"
        "Rahul,Patel,rahul.csv@example.com,9876543210,ABC Technologies,"
        "Software Engineer,Ahmedabad,Gujarat,India,,ACTIVE,WEBSITE\n"
    )

    response = client.post(
        "/api/v1/customers/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("customers.csv", csv_content, "text/csv")}
    )

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "COMPLETED"
    assert result["success_rows"] == 1
    assert result["failed_rows"] == 0
    customer = db_session.query(Customer).filter_by(
        email="rahul.csv@example.com"
    ).one()
    assert customer.company_id is None


def test_customer_company_filter(client, db_session):
    token = get_admin_token(
        client, db_session, "companyfilteradmin@example.com"
    )

    customer1 = Customer(
        first_name="Amit",
        last_name="Patel",
        email="amit.company@example.com",
        phone="9876543210",
        company_name="Google",
        status="ACTIVE"
    )

    customer2 = Customer(
        first_name="Rahul",
        last_name="Shah",
        email="rahul.company@example.com",
        phone="9876543211",
        company_name="Microsoft",
        status="ACTIVE"
    )

    db_session.add_all([customer1, customer2])
    db_session.commit()

    response = client.get(
        "/api/v1/customers/search?company=Google",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["company_name"] == "Google"
def test_customer_source_filter(client, db_session):
    token = get_admin_token(
        client, db_session, "sourcefilteradmin@example.com"
    )

    customer1 = Customer(
        first_name="Amit",
        last_name="Patel",
        email="amit.source@example.com",
        phone="9876543210",
        source="WEBSITE",
        status="ACTIVE"
    )

    customer2 = Customer(
        first_name="Rahul",
        last_name="Shah",
        email="rahul.source@example.com",
        phone="9876543211",
        source="REFERRAL",
        status="ACTIVE"
    )

    db_session.add_all([customer1, customer2])
    db_session.commit()

    response = client.get(
        "/api/v1/customers/search?source=WEBSITE",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["source"] == "WEBSITE"
def test_customer_pagination_limit_one(client, db_session):
    token = get_admin_token(
        client, db_session, "limitoneadmin@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?page=1&limit=1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    result = response.json()

    assert len(result["data"]) == 1
    assert result["pagination"]["limit"] == 1
    assert result["pagination"]["total_records"] == 3
    assert result["pagination"]["total_pages"] == 3
def test_customer_pagination_page_beyond_records(client, db_session):
    token = get_admin_token(
        client, db_session, "beyondpageadmin@example.com"
    )

    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?page=5&limit=2",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["data"] == []
    assert result["pagination"]["page"] == 5
    assert result["pagination"]["total_records"] == 3
    assert result["pagination"]["total_pages"] == 2
def test_customer_invalid_sort_field(client, db_session):
    token = get_admin_token(
        client, db_session, "invalidsortadmin@example.com"
    )

    response = client.get(
        "/api/v1/customers/search?sort_by=email",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422
def test_customer_invalid_sort_order(client, db_session):
    token = get_admin_token(
        client, db_session, "invalidorderadmin@example.com"
    )

    response = client.get(
        "/api/v1/customers/search?order=random",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422
def test_customer_search_by_email(client, db_session):
    token = get_admin_token(client, db_session, "emailsearchadmin@example.com")
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=amit.test@example.com",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["email"] == "amit.test@example.com"
def test_customer_search_by_phone(client, db_session):
    token = get_admin_token(client, db_session, "phonesearchadmin@example.com")
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=9876543211",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["phone"] == "9876543211"
def test_customer_search_by_company(client, db_session):
    token = get_admin_token(client, db_session, "companysearchadmin@example.com")

    customer = Customer(
        first_name="Amit",
        last_name="Patel",
        email="amit.google@example.com",
        phone="9876543210",
        company_name="Google",
        status="ACTIVE"
    )

    db_session.add(customer)
    db_session.commit()

    response = client.get(
        "/api/v1/customers/search?keyword=Google",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["company_name"] == "Google"
def test_customer_search_no_results(client, db_session):
    token = get_admin_token(client, db_session, "nosearchadmin@example.com")
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=UnknownPerson123",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["pagination"]["total_records"] == 0
def test_customer_search_case_insensitive(client, db_session):
    token = get_admin_token(client, db_session, "casesearchadmin@example.com")
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=AMIT",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["first_name"] == "Amit"
def test_customer_search_with_spaces(client, db_session):
    token = get_admin_token(client, db_session, "spacesearchadmin@example.com")
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=%20Amit%20",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
def test_customer_combined_filters(client, db_session):
    token = get_admin_token(client, db_session, "combinedfilteradmin@example.com")
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?city=Ahmedabad&status=ACTIVE",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    for customer in response.json()["data"]:
        assert customer["city"] == "Ahmedabad"
        assert customer["status"] == "ACTIVE"
def test_customer_pagination_max_limit(client, db_session):
    token = get_admin_token(client, db_session, "maxlimitadmin@example.com")

    response = client.get(
        "/api/v1/customers/search?page=1&limit=100",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["limit"] == 100
def test_customer_search_by_last_name(client, db_session):
    token = get_admin_token(
        client, db_session, "lastnamesearchadmin@example.com"
    )
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=Patel",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["last_name"] == "Patel"
def test_customer_put_missing_required_fields(client, db_session):
    token = get_admin_token(
        client, db_session, "putmissingadmin@example.com"
    )

    customer = Customer(
        first_name="Priya",
        last_name="Shah",
        email="priya.put@example.com",
        phone="9876543210",
        status="ACTIVE"
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"first_name": "Updated"}
    )

    assert response.status_code == 422
def test_customer_put_null_required_field(client, db_session):
    token = get_admin_token(
        client, db_session, "putnulladmin@example.com"
    )

    customer = Customer(
        first_name="Nisha",
        last_name="Patel",
        email="nisha.put@example.com",
        phone="9876543210",
        status="ACTIVE"
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": None,
            "last_name": "Patel",
            "email": "nisha.put@example.com",
            "phone": "9876543210"
        }
    )

    assert response.status_code == 422

def test_all_roles_can_view_customers(client, db_session):
    create_test_customers(db_session)

    roles = [
        UserRole.ADMIN,
        UserRole.MANAGER,
        UserRole.EMPLOYEE,
        UserRole.VIEWER
    ]

    for role in roles:
        email = f"{role.value.lower()}_view@example.com"

        client.post(
            "/api/v1/auth/register",
            json={
                "name": "Role View User",
                "email": email,
                "password": "TestPassword123"
            }
        )

        user = db_session.query(User).filter(
            User.email == email
        ).first()

        user.role = role
        db_session.commit()

        login = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": "TestPassword123"
            }
        )

        assert login.status_code == 200
        token = login.json()["access_token"]

        response = client.get(
            "/api/v1/customers/search",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200, (
            f"{role.value} should be able to view customers"
        )

def test_manager_and_employee_can_create_customers(client, db_session):
    for role in [UserRole.MANAGER, UserRole.EMPLOYEE]:
        email = f"{role.value.lower()}_create@example.com"

        client.post(
            "/api/v1/auth/register",
            json={
                "name": "Customer Creator",
                "email": email,
                "password": "TestPassword123"
            }
        )

        user = db_session.query(User).filter(
            User.email == email
        ).first()

        user.role = role
        db_session.commit()

        login = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": "TestPassword123"
            }
        )

        assert login.status_code == 200
        token = login.json()["access_token"]

        response = client.post(
            "/api/v1/customers/",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "first_name": "Test",
                "last_name": role.value,
                "email": f"customer_{role.value.lower()}@example.com",
                "phone": "9876543210"
            }
        )

        assert response.status_code == 201, (
            f"{role.value} should be able to create customers"
        )

def test_manager_can_update_customer(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Manager Update",
            "email": "manager_update@example.com",
            "password": "TestPassword123"
        }
    )

    manager = db_session.query(User).filter(
        User.email == "manager_update@example.com"
    ).first()

    manager.role = UserRole.MANAGER
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager_update@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]

    customer = Customer(
        first_name="Original",
        last_name="Customer",
        email="manager.customer@example.com",
        phone="9876543210",
        status="ACTIVE"
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.put(
        f"/api/v1/customers/{customer.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Updated",
            "last_name": "Customer",
            "email": "manager.customer@example.com",
            "phone": "9876543210",
            "status": "ACTIVE"
        }
    )

    assert response.status_code == 200
    assert response.json()["first_name"] == "Updated"

def create_role_token(client, db_session, email, role):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Role Test User",
            "email": email,
            "password": "TestPassword123"
        }
    )

    user = db_session.query(User).filter(
        User.email == email
    ).first()

    user.role = role
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "TestPassword123"
        }
    )

    assert login.status_code == 200
    return login.json()["access_token"]


def test_admin_can_restore_deleted_customer(client, db_session):
    token = get_admin_token(
        client, db_session, "restoreadmin@example.com"
    )

    customer = Customer(
        first_name="Deleted",
        last_name="Customer",
        email="restore.customer@example.com",
        phone="9876543210",
        status="ACTIVE",
        is_deleted=True
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.patch(
        f"/api/v1/customers/{customer.id}/restore",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    db_session.refresh(customer)
    assert customer.is_deleted is False
    assert customer.deleted_at is None


def test_non_admin_cannot_restore_deleted_customer(client, db_session):
    customer = Customer(
        first_name="Deleted",
        last_name="Customer",
        email="restore.denied@example.com",
        phone="9876543210",
        status="ACTIVE",
        is_deleted=True
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    roles = [
        UserRole.MANAGER,
        UserRole.EMPLOYEE,
        UserRole.VIEWER
    ]

    for role in roles:
        token = create_role_token(
            client,
            db_session,
            f"{role.value.lower()}_restore@example.com",
            role
        )

        response = client.patch(
            f"/api/v1/customers/{customer.id}/restore",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 403

def test_all_roles_cannot_permanently_delete_customer(client, db_session):
    roles = [
        UserRole.ADMIN,
        UserRole.MANAGER,
        UserRole.EMPLOYEE,
        UserRole.VIEWER
    ]

    for role in roles:
        customer = Customer(
            first_name="Delete",
            last_name="Denied",
            email=f"delete.{role.value.lower()}@example.com",
            phone="9876543210",
            status="ACTIVE"
        )
        db_session.add(customer)
        db_session.commit()
        db_session.refresh(customer)

        token = create_role_token(
            client,
            db_session,
            f"{role.value.lower()}_delete@example.com",
            role
        )

        response = client.delete(
            f"/api/v1/customers/{customer.id}",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code in (200, 403)

        db_session.refresh(customer)

        # Customer must never be permanently deleted.
        assert db_session.query(Customer).filter(
            Customer.id == customer.id
        ).first() is not None

        if response.status_code == 200:
            assert customer.is_deleted is True
            assert customer.deleted_at is not None
        else:
            assert customer.is_deleted is False


def test_restore_nonexistent_deleted_customer(client, db_session):
    token = get_admin_token(
        client, db_session, "restoremissingadmin@example.com"
    )

    response = client.patch(
        "/api/v1/customers/00000000-0000-0000-0000-000000000001/restore",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_customer_search_endpoint(client, db_session):
    token = get_admin_token(
        client, db_session, "searchendpointadmin@example.com"
    )
    create_test_customers(db_session)

    response = client.get(
        "/api/v1/customers/search?keyword=RAHUL",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total_records"] == 1
    assert response.json()["data"][0]["first_name"] == "Rahul"


def test_admin_can_soft_delete_and_restore_customer(client, db_session):
    token = get_admin_token(
        client, db_session, "softdeleteadmin@example.com"
    )
    customer = Customer(
        first_name="Soft",
        last_name="Delete",
        email="soft.delete@example.com",
        phone="9876543210",
        status="ACTIVE",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)
    headers = {"Authorization": f"Bearer {token}"}

    delete_response = client.patch(
        f"/api/v1/customers/{customer.id}/soft-delete",
        headers=headers,
    )

    assert delete_response.status_code == 200
    db_session.refresh(customer)
    assert customer.is_deleted is True
    assert customer.deleted_at is not None
    assert client.get(
        f"/api/v1/customers/{customer.id}",
        headers=headers,
    ).status_code == 404

    restore_response = client.patch(
        f"/api/v1/customers/{customer.id}/restore",
        headers=headers,
    )

    assert restore_response.status_code == 200
    db_session.refresh(customer)
    assert customer.is_deleted is False
    assert customer.deleted_at is None
    assert client.get(
        f"/api/v1/customers/{customer.id}",
        headers=headers,
    ).status_code == 200



def test_customer_notification_failure_is_logged():
    with patch(
        "app.utils.background_tasks.logger.info",
        side_effect=Exception("Notification failed")
    ):
        with patch(
            "app.utils.background_tasks.logger.exception"
        ) as mock_logger:

            background_tasks.send_customer_notification(
                "test@example.com"
            )

            mock_logger.assert_called_once_with(
                "Customer notification task failed"
            )
def test_customer_creation_succeeds_when_notification_fails(
    client, db_session
):
    with patch(
        "app.utils.background_tasks.logger.info",
        side_effect=Exception("Notification failed")
    ):
        with patch(
            "app.utils.background_tasks.logger.exception"
        ) as mock_logger:

            token = create_role_token(
                client,
                db_session,
                "background_test_admin@example.com",
                UserRole.ADMIN
            )

            response = client.post(
                "/api/v1/customers",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "first_name": "Background",
                    "last_name": "Failure",
                    "email": "background.failure@example.com",
                    "phone": "9876543210"
                }
            )

            assert response.status_code == 201
            mock_logger.assert_called_once()

    customer = db_session.query(Customer).filter(
        Customer.email == "background.failure@example.com"
    ).first()

    assert customer is not None