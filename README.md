
# Customer Management API

A RESTful Customer Management API built using FastAPI, Python, PostgreSQL, and SQLAlchemy.

## Technologies Used
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic
- Uvicorn

## Features
- Paginated, searchable, filterable, sortable customer APIs
- JWT authentication and Argon2 password hashing
- Role-based authorization for ADMIN, MANAGER, EMPLOYEE, and VIEWER
- Employee access limited to assigned customers
- Admin-only user and role management
- Admin-only restoration of soft-deleted customers; direct deletion is disabled
- UUID-based customer identification
- Input validation

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/auth/register | Public registration (EMPLOYEE role) |
| POST | /api/v1/auth/login | Authenticate and issue an access token |
| GET | /api/v1/auth/me | Get the authenticated user's profile |
| GET | /api/v1/users/ | List users (ADMIN) |
| GET | /api/v1/users/{user_id} | Get a user (ADMIN) |
| PATCH | /api/v1/users/{user_id}/role | Change a user's role (ADMIN) |
| PATCH | /api/v1/users/{user_id}/status | Activate/deactivate a user (ADMIN) |
| POST | /api/v1/customers | Create a customer (ADMIN, MANAGER, EMPLOYEE) |
| GET | /api/v1/customers | List customers (all roles) |
| GET | /api/v1/customers/search | Search customers (all roles) |
| GET | /api/v1/customers/{customer_id} | Get a customer (all roles) |
| PUT | /api/v1/customers/{customer_id} | Replace a customer (ADMIN, MANAGER, assigned EMPLOYEE) |
| PATCH | /api/v1/customers/{customer_id} | Partially update a customer (ADMIN, MANAGER, assigned EMPLOYEE) |
| PATCH | /api/v1/customers/{customer_id}/soft-delete | Soft-delete a customer (ADMIN, MANAGER, assigned EMPLOYEE) |
| PATCH | /api/v1/customers/{customer_id}/restore | Restore a customer (ADMIN) |
| DELETE | /api/v1/customers/{customer_id} | Disabled; returns 403 |

Send the login token in the `Authorization: Bearer <token>` header to protected endpoints. Inactive users are checked against the database on every protected request, so disabling an account invalidates its existing token.

To delete a customer without permanently removing the database record, call the `soft-delete` PATCH endpoint. It sets `is_deleted` and `deleted_at`; soft-deleted customers are excluded from normal reads. An administrator can restore the record with the `restore` endpoint. Direct DELETE requests remain forbidden for every role.

### Get All Customers

`GET /api/v1/customers` supports pagination, search, filters, and sorting. The same query parameters are available from `GET /api/v1/customers/search`:

```text
/api/v1/customers?page=1&limit=10&keyword=rahul&status=ACTIVE&city=Ahmedabad&source=WEBSITE&sort_by=created_at&order=desc
```

Pagination defaults to `page=1` and `limit=10`; the limit cannot exceed 100. Search matches first name, last name, email, phone, or company name, ignoring case. A blank search keyword is rejected. Status, city, state, country, source, and company filters are combined with AND. Sorting supports `first_name`, `last_name`, `created_at`, and `updated_at`; defaults are `sort_by=created_at` and `order=asc`. Only `asc` and `desc` are accepted. Employees can only list and access customers assigned to themselves; customers created by an employee are automatically assigned to that employee.

The response contains `success`, `data`, and pagination metadata: `page`, `limit`, `total_records`, and `total_pages`.

## Run the Project

Install dependencies:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, set `DATABASE_URL` and a private random `SECRET_KEY`, and optionally configure `ACCESS_TOKEN_EXPIRE_MINUTES` (default: 30).

Apply database migrations:

```bash
alembic upgrade head
```

Start the server:

```bash
uvicorn app.main:app --reload
```

Open Swagger documentation:

http://127.0.0.1:8000/docs

## Database
PostgreSQL is used as the database, with SQLAlchemy as the ORM. Schema changes are managed through Alembic; the application does not create tables at startup.

Run the API test suite with:

```bash
pytest
```

## Project Status
Stage 2 authentication, customer search/list operations, RBAC, user administration, and migrations are implemented.



## Technical Implementation Explanation

### 1. Database Model
The Customer model is created using SQLAlchemy 2.0.
It defines the customer table and its fields, including UUID primary key, first name, last name, email, phone, company details, status, source, and timestamps.
Email is unique at the database level.

### 2. Pydantic Schemas
Pydantic schemas are used for request validation and response formatting.

- CustomerCreate: Validates customer creation data.
- CustomerUpdate and CustomerPatch: Separate full-replacement and partial-update request schemas.
- CustomerResponse: Defines the customer data returned by the API.

### 3. Database Session Dependency
A database session is created using SQLAlchemy's session factory.
FastAPI dependency injection provides a database session to the API routes.
The session is properly closed after each request.

### 4. Error Handling
The API handles errors using appropriate HTTP status codes:

- 201: Customer created successfully.
- 200: Data retrieved or updated successfully.
- 403: Operation denied by role-based permissions or direct deletion disabled.
- 404: Customer not found.
- 409: Duplicate email address.
- 422: Request validation error.
- 503: Database unavailable.
- 500: Unexpected server error.

Database transactions are committed after successful operations and rolled back when database errors occur.
Sensitive information and internal database errors are not exposed in API responses.
