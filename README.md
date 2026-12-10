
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
- Create a customer
- Retrieve all customers
- Retrieve a customer by ID
- Update customer details
- Delete a customer
- UUID-based customer identification
- Input validation

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/customers | Create customer |
| GET | /api/v1/customers | Get customers with pagination, search, filters, and sorting |
| GET | /api/v1/customers/{customer_id} | Get customer by ID |
| PUT | /api/v1/customers/{customer_id} | Update customer |
| DELETE | /api/v1/customers/{customer_id} | Delete customer |

### Get All Customers

Use the single `GET /api/v1/customers` endpoint for pagination, search, filters, and sorting:

```text
/api/v1/customers?page=1&limit=10&keyword=rahul&status=ACTIVE&city=Ahmedabad&source=WEBSITE&sort_by=created_at&order=desc
```

Pagination defaults to `page=1` and `limit=10`; the limit cannot exceed 100. Search matches first name, last name, email, phone, or company name, ignoring case. A blank search keyword is rejected. Status, city, state, country, source, and company filters are combined with AND. Sorting supports `first_name`, `last_name`, `created_at`, and `updated_at`; defaults are `sort_by=created_at` and `order=asc`. Only `asc` and `desc` are accepted.

The response contains `success`, `data`, and pagination metadata: `page`, `limit`, `total_records`, and `total_pages`.

## Run the Project

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the server:

```bash
uvicorn app.main:app --reload
```

Open Swagger documentation:

http://127.0.0.1:8000/docs

## Database
PostgreSQL is used as the database, with SQLAlchemy as the ORM.

## Project Status
CRUD operations (Create, Read, Update, Delete) implemented and tested.



## Technical Implementation Explanation

### 1. Database Model
The Customer model is created using SQLAlchemy 2.0.
It defines the customer table and its fields, including UUID primary key, first name, last name, email, phone, company details, status, source, and timestamps.
Email is unique at the database level.

### 2. Pydantic Schemas
Pydantic schemas are used for request validation and response formatting.

- CustomerCreate: Validates customer creation data.
- CustomerUpdate: Validates all editable customer fields during updates.
- CustomerResponse: Defines the customer data returned by the API.

### 3. Database Session Dependency
A database session is created using SQLAlchemy's session factory.
FastAPI dependency injection provides a database session to the API routes.
The session is properly closed after each request.

### 4. Error Handling
The API handles errors using appropriate HTTP status codes:

- 201: Customer created successfully.
- 200: Data retrieved or updated successfully.
- 204: Customer deleted successfully.
- 404: Customer not found.
- 409: Duplicate email address.
- 422: Request validation error.
- 503: Database unavailable.
- 500: Unexpected server error.

Database transactions are committed after successful operations and rolled back when database errors occur.
Sensitive information and internal database errors are not exposed in API responses.
