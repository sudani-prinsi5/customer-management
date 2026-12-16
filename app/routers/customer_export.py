
import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.customer import Customer
from app.permissions import require_customer_view
from app.utils.audit import create_audit_log
from datetime import datetime, timezone

router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customer Export"]
)


# def protect_csv_formula(value):
#     """
#     Prevent CSV formula injection.
#     """
#     if value is None:
#         return ""

#     value = str(value)

#     if value.startswith(("=", "+", "-", "@", "\t", "\r")):
#         return "'" + value

#     return value
def protect_csv_formula(value):
    if value is None:
        return ""

    value = str(value)

    check_value = value.lstrip(" \t\r\n")

    if check_value.startswith(("=", "+", "-", "@")):
        return "'" + value

    return value

@router.get("/export")
def export_customers_csv(
    keyword: str | None = Query(default=None),
    status: str | None = Query(default=None),
    city: str | None = Query(default=None),
    state: str | None = Query(default=None),
    country: str | None = Query(default=None),
    company: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(require_customer_view)
):
    query = db.query(Customer).filter(
        Customer.is_deleted.is_(False)
    )

    # Employee can export only assigned customers
    from app.models.user import UserRole

    if current_user.role == UserRole.EMPLOYEE:
        query = query.filter(
            Customer.assigned_to_id == current_user.id
        )

    # Apply filters
    if keyword:
        search = f"%{keyword}%"
        query = query.filter(
            Customer.first_name.ilike(search)
            | Customer.last_name.ilike(search)
            | Customer.email.ilike(search)
            | Customer.company_name.ilike(search)
        )

    if status:
        query = query.filter(Customer.status == status)

    if city:
        query = query.filter(Customer.city.ilike(f"%{city}%"))

    if state:
        query = query.filter(Customer.state.ilike(f"%{state}%"))

    if country:
        query = query.filter(Customer.country.ilike(f"%{country}%"))

    if company:
        query = query.filter(
            Customer.company_name.ilike(f"%{company}%")
        )

    customers = query.order_by(Customer.created_at.desc()).all()
    # Create audit log for CSV export
    create_audit_log(
        db=db,
        actor_user_id=current_user.id,
        action="CUSTOMER_CSV_EXPORTED",
        target_type="CustomerExport",
        target_id="CSV_EXPORT",
        after_data={
            "exported_rows": len(customers),
            "filters": {
                "keyword": keyword,
                "status": status,
                "city": city,
                "state": state,
                "country": country,
                "company": company
            }
        }
    )

    db.commit()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)

    headers = [
        "first_name",
        "last_name",
        "email",
        "phone",
        "company_name",
        "job_title",
        "city",
        "state",
        "country",
        "address",
        "status",
        "source"
    ]

    writer.writerow(headers)

    for customer in customers:
        writer.writerow([
            protect_csv_formula(customer.first_name),
            protect_csv_formula(customer.last_name),
            protect_csv_formula(customer.email),
            protect_csv_formula(customer.phone),
            protect_csv_formula(customer.company_name),
            protect_csv_formula(customer.job_title),
            protect_csv_formula(customer.city),
            protect_csv_formula(customer.state),
            protect_csv_formula(customer.country),
            protect_csv_formula(customer.address),
            protect_csv_formula(customer.status.value),
            protect_csv_formula(
                customer.source.value if customer.source else ""
            )
        ])

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=customers.csv"
        }
    )
