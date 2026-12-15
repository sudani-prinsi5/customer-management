from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.user import UserRole
from app.schemas.company import CompanyCreate, CompanyResponse
from app.permissions import require_roles
from app.utils.audit import create_audit_log

router = APIRouter(
    prefix="/api/v1/companies",
    tags=["Companies"]
)


@router.post(
    "",
    response_model=CompanyResponse,
    status_code=status.HTTP_201_CREATED
)
def create_company(
    company_data: CompanyCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER)
    )
):
    company = Company(
        name=company_data.name,
        website=str(company_data.website) if company_data.website else None,
        industry=company_data.industry
    )

    db.add(company)
    db.flush() #It makes the new company ID available before creating its audit record. Both records are then committed together.

    create_audit_log(
        db=db,
        actor_user_id=current_user.id,
        action="CREATE",
        target_type="COMPANY",
        target_id=str(company.id),
        after_data={
            "name": company.name,
            "website": company.website,
            "industry": company.industry
        }
    )

    db.commit()
    db.refresh(company)

    return company
@router.get(
    "",
    response_model=list[CompanyResponse]
)
def get_companies(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(
        UserRole.ADMIN,
        UserRole.MANAGER,
        UserRole.EMPLOYEE,
        UserRole.VIEWER
    ))
):
    return db.query(Company).order_by(Company.name).all()


@router.get(
    "/{company_id}",
    response_model=CompanyResponse
)
def get_company(
    company_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(
        UserRole.ADMIN,
        UserRole.MANAGER,
        UserRole.EMPLOYEE,
        UserRole.VIEWER
    ))
):
    company = db.query(Company).filter(
        Company.id == company_id
    ).first()

    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )

    return company