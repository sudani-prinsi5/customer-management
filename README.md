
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
| POST | /customers/ | Create customer |
| GET | /customers/ | Get all customers |
| GET | /customers/{customer_id} | Get customer by ID |
| PUT | /customers/{customer_id} | Update customer |
| DELETE | /customers/{customer_id} | Delete customer |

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
