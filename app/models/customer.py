
import uuid
import enum

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Enum,
    Uuid,
    ForeignKey,
    Boolean,
    func
)
from sqlalchemy.orm import Mapped, mapped_column,relationship
from sqlalchemy import Index
from app.database import Base


# Customer status options
class CustomerStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    PROSPECT = "PROSPECT"
    BLOCKED = "BLOCKED"


# Customer source options
class CustomerSource(str, enum.Enum):
    WEBSITE = "WEBSITE"
    REFERRAL = "REFERRAL"
    LINKEDIN = "LINKEDIN"
    ADVERTISEMENT = "ADVERTISEMENT"
    OTHER = "OTHER"


# Customer database model
class Customer(Base):

    __tablename__ = "customers"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Required fields
    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    phone: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    # Optional fields
    company_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True
    )
    job_title: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    city: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    state: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    country: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )
        # Employee assigned to this customer
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    # Status and source
    status: Mapped[CustomerStatus] = mapped_column(
        Enum(
            CustomerStatus,
            native_enum=False,
            create_constraint=True
        ),
        nullable=False
    )

    source: Mapped[CustomerSource | None] = mapped_column(
        Enum(
            CustomerSource,
            native_enum=False,
            create_constraint=True
        ),
        nullable=True
    )
    # Soft delete fields
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    deleted_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    company = relationship(
        "Company",
        back_populates="customers"
    )
    # Timestamps
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    __table_args__ = (
        Index("ix_customers_status", "status"),
        Index("ix_customers_city", "city"),
        Index("ix_customers_state", "state"),
        Index("ix_customers_country", "country"),
        Index("ix_customers_source", "source"),
        Index("ix_customers_company_id", "company_id"),
        Index("ix_customers_assigned_to_id", "assigned_to_id"),
        Index("ix_customers_is_deleted_status", "is_deleted", "status"),
    )