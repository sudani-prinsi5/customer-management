
import csv
import io
import uuid
from datetime import datetime, timezone
from app.models.company import Company
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException,
    status
)
from pydantic import ValidationError
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.customer import (
    Customer,
    CustomerStatus,
    CustomerSource
)
from app.models.import_job import ImportJob
from app.models.user import UserRole
from app.permissions import require_customer_create
from app.schemas.customer import CustomerCreate
from app.utils.audit import create_audit_log


router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customer Import"]
)

MAX_FILE_SIZE = 5 * 1024 * 1024
BATCH_SIZE = 100

REQUIRED_HEADERS = {
    "first_name",
    "last_name",
    "email",
    "phone"
}

ALLOWED_HEADERS = {
    "first_name",
    "last_name",
    "email",
    "phone",
    "company_name",
    "company_id",
    "job_title",
    "city",
    "state",
    "country",
    "address",
    "status",
    "source"
}

OPTIONAL_FIELDS = {
    "company_name",
    "company_id",
    "job_title",
    "city",
    "state",
    "country",
    "address",
    "source"
}


@router.post("/import")
async def import_customers_csv(
    file: UploadFile = File(...),
    current_user=Depends(require_customer_create),
    db: Session = Depends(get_db)
):
    # 1. Validate file extension
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are allowed."
        )

    # 2. Read uploaded file
    contents = await file.read()
    await file.close()

    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file is empty."
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="CSV file size must not exceed 5 MB."
        )

    # 3. Validate UTF-8 encoding
    try:
        decoded_contents = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must use UTF-8 encoding."
        )

    # 4. Read CSV
    try:
        csv_reader = csv.DictReader(
            io.StringIO(decoded_contents)
        )

        if not csv_reader.fieldnames:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV file must contain headers."
            )

        headers = csv_reader.fieldnames

        if len(headers) != len(set(headers)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate CSV headers are not allowed."
            )

        header_set = set(headers)

        missing_headers = REQUIRED_HEADERS - header_set
        unknown_headers = header_set - ALLOWED_HEADERS

        if missing_headers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required headers: {sorted(missing_headers)}"
            )

        if unknown_headers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown CSV headers: {sorted(unknown_headers)}"
            )

        # 5. Validate CSV rows
        valid_rows = []
        errors = []
        total_rows = 0

        for row in csv_reader:
            total_rows += 1
            row_number = csv_reader.line_num

            try:
                # Reject rows with missing or extra columns
                if None in row or any(
                    row.get(header) is None for header in headers
                ):
                    raise ValueError(
                        "Row has missing or extra columns."
                    )

                row_data = {
                    key: value.strip() if value is not None else None
                    for key, value in row.items()
                }
                for field in OPTIONAL_FIELDS:
                    if row_data.get(field) == "":
                        row_data[field] = None

                customer_data = CustomerCreate.model_validate(
                    row_data
                )
                # if customer_data.company_id is not None:
                #     company = db.query(Company).filter(
                #         Company.id == customer_data.company_id
                #     ).first()

                #     if company is None:
                #         raise ValueError("Company not found.")
                valid_rows.append({
                    "row_number": row_number,
                    "data": customer_data
                })

            except (ValidationError, ValueError) as exc:
                errors.append({
                    "row": row_number,
                    "error": str(exc)
                })

        # 6. Create ImportJob
        import_job = ImportJob(
            id=uuid.uuid4(),
            requested_by=current_user.id,
            status="PROCESSING",
            total_rows=total_rows,
            success_rows=0,
            failed_rows=len(errors)
        )

        db.add(import_job)
        db.commit()
        db.refresh(import_job)

        # 7. Check existing database emails
        emails = [
            item["data"].email
            for item in valid_rows
        ]

        existing_emails = set()

        if emails:
            existing_emails = {
                email
                for (email,) in db.query(Customer.email).filter(
                    Customer.email.in_(emails)
                ).all()
            }

        seen_emails = set()
        success_rows = 0
        failed_rows = len(errors)

        # 8. Process valid rows in batches
        for start in range(0, len(valid_rows), BATCH_SIZE):

            batch = valid_rows[start:start + BATCH_SIZE]

            for item in batch:
                row_number = item["row_number"]
                data = item["data"]

                email = data.email

                # Check database duplicates
                if email in existing_emails:
                    failed_rows += 1
                    errors.append({
                        "row": row_number,
                        "error": f"Email already exists: {email}"
                    })
                    continue

                # Check CSV duplicates
                if email in seen_emails:
                    failed_rows += 1
                    errors.append({
                        "row": row_number,
                        "error": f"Duplicate email in CSV: {email}"
                    })
                    continue

                seen_emails.add(email)

                try:
                    with db.begin_nested():

                        customer_values = data.model_dump()

                        customer_values["status"] = CustomerStatus(
                            customer_values["status"]
                        )

                        if customer_values["source"] is not None:
                            customer_values["source"] = CustomerSource(
                                customer_values["source"]
                            )

                        if current_user.role == UserRole.EMPLOYEE:
                            customer_values["assigned_to_id"] = (
                                current_user.id
                            )

                        new_customer = Customer(
                            **customer_values
                        )

                        db.add(new_customer)
                        db.flush()

                        create_audit_log(
                            db,
                            actor_user_id=current_user.id,
                            action="CREATE",
                            target_type="CUSTOMER",
                            target_id=str(new_customer.id),
                            after_data={
                                "first_name": new_customer.first_name,
                                "last_name": new_customer.last_name,
                                "email": new_customer.email
                            }
                        )

                    success_rows += 1
                    existing_emails.add(email)

                except IntegrityError:
                    failed_rows += 1
                    errors.append({
                        "row": row_number,
                        "error": "Customer could not be inserted. Check for duplicate data."
                    })

            # Commit each batch
            db.commit()

        # 9. Update ImportJob
        import_job = db.query(ImportJob).filter(
            ImportJob.id == import_job.id
        ).first()

        import_job.success_rows = success_rows
        import_job.failed_rows = failed_rows
        import_job.status = (
            "COMPLETED" if failed_rows == 0
            else "COMPLETED_WITH_ERRORS"
        )
        import_job.completed_at = datetime.now(timezone.utc)

        # 10. Create CSV import audit log
        create_audit_log(
            db,
            actor_user_id=current_user.id,
            action="CSV_IMPORT",
            target_type="IMPORT_JOB",
            target_id=str(import_job.id),
            after_data={
                "total_rows": total_rows,
                "success_rows": success_rows,
                "failed_rows": failed_rows,
                "status": import_job.status
            }
        )

        db.commit()

        return {
            "message": "CSV import completed.",
            "import_job_id": str(import_job.id),
            "status": import_job.status,
            "total_rows": total_rows,
            "success_rows": success_rows,
            "failed_rows": failed_rows,
            "errors": errors
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CSV import failed. Please check the CSV file and try again."
        )
