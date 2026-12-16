# Customer Management API

A RESTful Customer Management API built using FastAPI, Python, PostgreSQL, and SQLAlchemy.

## Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy 2.0
- Pydantic v2
- Uvicorn
- JWT Authentication
- Argon2 Password Hashing
- Alembic
- Pytest

## Features

### Customer Management
- Paginated, searchable, filterable, sortable customer APIs
- UUID-based customer identification
- Input validation
- Unique customer email validation
- Customer creation, retrieval, full update, and partial update
- Employee access limited to assigned customers
- Automatic employee assignment when an employee creates a customer
- Customer reassignment through PATCH

### Authentication and Authorization
- JWT authentication and Argon2 password hashing
- Role-based authorization for ADMIN, MANAGER, EMPLOYEE, and VIEWER
- Public registration assigns the EMPLOYEE role
- Admin-only user and role management
- Inactive users are checked against the database on every protected request, so disabling an account invalidates its existing token.

### Company and Customer Relationships
- Company management APIs
- One company can have multiple customers
- Optional company association for customers
- Customer notes with creator information
- Customer activity history
- Customer access checks for notes and activities

### Soft Delete and Restore
- Soft deletion using `is_deleted` and `deleted_at`
- Admin-only restoration of soft-deleted customers
- Soft-deleted customers are excluded from normal customer reads, searches, filters, and exports
- Direct permanent customer deletion is disabled
- Repeated delete and restore requests are handled predictably

### CSV Import and Export
- CSV customer import using multipart/form-data
- CSV header and row validation
- Email normalization
- Duplicate detection against the database and within uploaded files
- Row-level import error reporting
- ImportJob tracking in PostgreSQL
- Import status and success/failure counts
- CSV export with customer filters and access permissions
- Soft-deleted customers excluded from exports
- CSV formula injection protection for values beginning with `=`, `+`, `-`, or `@`

### Audit Logging
- Audit records for important state-changing operations
- Customer creation and updates
- Customer soft deletion and restoration
- Customer reassignment and relationship changes
- CSV import and export activity
- User role and account status changes
- Audit records include actor, target, action, and relevant metadata
- Append-only application behavior for audit records
- Admin-only access to all audit logs
- Sensitive information such as passwords, JWTs, and API keys is not stored in audit metadata

### Lightweight Background Tasks
- FastAPI BackgroundTasks for lightweight notification work
- Customer notification task scheduled after successful customer creation
- Customer and audit database changes are committed before scheduling the task
- Task exceptions are caught and logged
- Notification task failure does not turn a successful customer creation into a failed API response
- No Celery or Redis

**Email integration note:** The current notification implementation is a placeholder. It logs that the notification task executed; it does not send an actual email. An email provider and sender configuration have not been set up.

### Production-Oriented Reliability
- Centralized exception handlers with consistent error responses
- Structured JSON application logging
- Request correlation ID generated for each request
- Request ID returned in the `X-Request-ID` response header
- Configuration loaded from environment variables
- CORS allowlist configured for the frontend development origin
- Liveness endpoint: `GET /health`
- Database readiness endpoint: `GET /health/db`
- Database indexes for unique email and commonly filtered fields
- Correct transaction boundaries and rollback handling
- SQLAlchemy session lifecycle and connection pool configuration
- Sensitive credentials and personal information are not intentionally written to application logs
- Alembic migrations for database schema changes

## API Endpoints

### Authentication APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | Public registration (EMPLOYEE role) |
| POST | `/api/v1/auth/login` | Authenticate and issue an access token |
| GET | `/api/v1/auth/me` | Get the authenticated user's profile |

### User Management APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/users/` | List users (ADMIN) |
| GET | `/api/v1/users/{user_id}` | Get a user (ADMIN) |
| PATCH | `/api/v1/users/{user_id}/role` | Change a user's role (ADMIN) |
| PATCH | `/api/v1/users/{user_id}/status` | Activate/deactivate a user (ADMIN) |

### Customer APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/customers` | Create a customer (ADMIN, MANAGER, EMPLOYEE) |
| GET | `/api/v1/customers` | List customers (all roles, according to access scope) |
| GET | `/api/v1/customers/search` | Search customers (all roles, according to access scope) |
| GET | `/api/v1/customers/{customer_id}` | Get a customer (according to access scope) |
| PUT | `/api/v1/customers/{customer_id}` | Replace a customer (ADMIN, MANAGER, assigned EMPLOYEE) |
| PATCH | `/api/v1/customers/{customer_id}` | Partially update a customer (ADMIN, MANAGER, assigned EMPLOYEE) |
| PATCH | `/api/v1/customers/{customer_id}/soft-delete` | Soft-delete a customer (authorized roles) |
| PATCH | `/api/v1/customers/{customer_id}/restore` | Restore a customer (ADMIN) |
| DELETE | `/api/v1/customers/{customer_id}` | Disabled; returns 403 |

### Company APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/companies` | Create a company (ADMIN, MANAGER) |
| GET | `/api/v1/companies` | List companies visible to the caller |
| GET | `/api/v1/companies/{id}` | Get company details |
| GET | `/api/v1/companies/{id}/customers` | List customers linked to a company |

### Customer Notes and Activities APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/customers/{id}/notes` | Add a customer note |
| GET | `/api/v1/customers/{id}/notes` | List notes for an accessible customer |
| GET | `/api/v1/customers/{id}/activities` | List activity history for an accessible customer |

### CSV Import and Export APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/customers/import` | Import customers from a CSV file |
| GET | `/api/v1/customers/export` | Export customers to CSV with filters and access scope |

Audit log viewing is protected by role-based authorization and is available to ADMIN according to the configured audit router.

## Authentication

Send the login token in the `Authorization: Bearer <token>` header to protected endpoints.

Inactive users are checked against the database on every protected request, so disabling an account invalidates its existing token.

## Customer Soft Deletion

To delete a customer without permanently removing the database record, call the soft-delete PATCH endpoint.

It sets `is_deleted` to `true` and `deleted_at` to the current UTC timestamp. Soft-deleted customers are excluded from normal reads, searches, filters, and exports.

An administrator can restore the record with the restore endpoint. Restoration clears `is_deleted` and `deleted_at`.

Direct DELETE requests remain forbidden for every role. Customer records are not permanently deleted through normal application APIs.

## Get All Customers

`GET /api/v1/customers` supports pagination, search, filters, and sorting. The same query parameters are available from `GET /api/v1/customers/search`.

Example:

```text
/api/v1/customers?page=1&limit=10&keyword=rahul&status=ACTIVE&city=Ahmedabad&source=WEBSITE&sort_by=created_at&order=desc
```

Pagination defaults to `page=1` and `limit=10`; the limit cannot exceed 100.

Search matches first name, last name, email, phone, or company name, ignoring case. A blank search keyword is rejected.

Status, city, state, country, source, and company filters are combined with AND.

Sorting supports `first_name`, `last_name`, `created_at`, and `updated_at`; defaults are `sort_by=created_at` and `order=asc`. Only `asc` and `desc` are accepted.

Employees can only list and access customers assigned to themselves. Customers created by an employee are automatically assigned to that employee.

The response contains `success`, `data`, and pagination metadata:

- `page`
- `limit`
- `total_records`
- `total_pages`

## Run the Project

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env`.

Set the database URL and a private random secret key.

Example configuration:

```env
DATABASE_URL=postgresql+psycopg://<db_user>:<db_password>@localhost:5432/customer_management
SECRET_KEY=<your_private_random_secret_key>
APP_ENV=development
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Optionally configure `ACCESS_TOKEN_EXPIRE_MINUTES` (default: 30).

Never commit the real `.env` file or credentials to GitHub.

### 3. Apply Database Migrations

```bash
alembic upgrade head
```

Database schema changes are managed through Alembic migrations. The application does not create tables at startup.

### 4. Start the Server

```bash
uvicorn app.main:app --reload
```

### 5. Open Swagger Documentation

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Database

PostgreSQL is used as the database, with SQLAlchemy 2.0 as the ORM.

The database is named `customer_management`.

The project uses:
- SQLAlchemy engine and session factory
- FastAPI database session dependency
- UUID primary keys
- Database-level email uniqueness
- Foreign-key relationships between related models
- Database indexes for commonly filtered customer fields
- Alembic for database schema migrations
- Transaction commits and rollback handling

## Testing

Run the API test suite with:

```bash
python -m pytest
```

The latest reported test result:

**73 tests passed.**

The test suite covers authentication, authorization, customer APIs, relationships, soft deletion, restoration, CSV functionality, audit logging, background task failure handling, and regression tests.

## Technical Implementation Explanation

### 1. Database Model

The Customer model is created using SQLAlchemy 2.0.

It defines the customer table and its fields, including UUID primary key, first name, last name, email, phone, company details, status, source, and timestamps.

Email is unique at the database level.

Additional models include:

- User
- Company
- CustomerNote
- CustomerActivity
- AuditLog
- ImportJob

Customer relationships include company association, employee assignment, notes, and activity history.

### 2. Pydantic Schemas

Pydantic schemas are used for request validation and response formatting.

- `CustomerCreate`: Validates customer creation data.
- `CustomerUpdate`: Validates full customer replacement.
- `CustomerPatch`: Validates partial customer updates.
- `CustomerResponse`: Defines the customer data returned by the API.

Separate schemas are used for other resources where required.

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

Centralized exception handlers provide a consistent error response format.

Database transactions are committed after successful operations and rolled back when errors occur.

Sensitive information and internal database errors are not exposed in API responses.

### 5. Authentication and RBAC

JWT is used for authentication.

Passwords are hashed using Argon2.

The project supports four roles:

- ADMIN
- MANAGER
- EMPLOYEE
- VIEWER

Backend dependencies and database queries enforce role permissions and customer record-level access.

Public registration cannot create an ADMIN account.

### 6. Company, Customer Notes, and Activities

The Company model supports one-to-many relationships with customers.

Customer notes store note content, customer association, creator information, and creation timestamp.

Customer activities store activity type, description, customer association, and creation timestamp.

Access checks ensure users can only access notes and activities for customers they are permitted to view.

### 7. Soft Delete and Restore

Customer deletion is implemented using soft deletion.

The customer database row is retained. The `is_deleted` field is set to `true` and `deleted_at` stores the deletion timestamp.

Normal customer list, search, filters, and export operations exclude deleted customers.

Only ADMIN can restore a customer.

### 8. CSV Import, ImportJob, and Export

CSV import validates headers and individual customer rows.

It normalizes email addresses and detects duplicates against the database and within the uploaded file.

ImportJob stores import status and summary information, including total, successful, and failed rows.

CSV export supports customer filters and access permissions.

Formula injection protection is applied to exported values beginning with `=`, `+`, `-`, or `@`.

### 9. Audit Logging

Audit records capture important state-changing operations.

They include actor information, target information, action, and relevant before/after metadata.

Audit records are append-only through normal application behavior.

ADMIN users can view audit logs. Unauthorized users cannot access all audit records.

Passwords, JWTs, API keys, and unnecessary sensitive customer information are not stored in audit metadata.

### 10. Lightweight Background Tasks

FastAPI BackgroundTasks is used for lightweight customer notification work.

The customer and audit changes are committed before the notification task is scheduled.

Task exceptions are caught and logged. A notification task failure does not corrupt the successful customer creation operation.

The current notification function is a placeholder; actual email delivery is not configured.

### 11. Production-Oriented Reliability

The project includes centralized exception handlers, structured JSON logging, request correlation IDs, environment-based configuration, and a CORS allowlist.

The following health endpoints are available:

- `GET /health`: Checks whether the API is running.
- `GET /health/db`: Checks database connectivity using `SELECT 1`.

Database indexes support commonly filtered fields. Alembic manages schema changes, and database transactions include rollback handling.

SQLAlchemy session lifecycle and connection pool settings are configured.

## Project Status

- Stage 1: Customer Management REST API implemented.
- Stage 2: Authentication, JWT, RBAC, advanced customer APIs, user administration, and migrations implemented.
- Stage 3: Relationships, soft deletion, restore, customer reassignment, CSV import/export, ImportJob tracking, audit logging, background tasks, reliability improvements, and regression tests implemented.

Latest reported test result: **73 passed**.

## Submission

The project submission includes:

- FastAPI application source code
- PostgreSQL database integration
- Alembic migration files
- Pydantic schemas
- API routers and authorization dependencies
- Automated test suite
- `requirements.txt`
- `.env.example`
- `README.md`
- Swagger API documentation

