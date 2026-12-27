import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.account_types import TaxTreatment, tax_treatment
from app.db.base import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_type: Mapped[str] = mapped_column(String(50), nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    closed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    pension_monthly_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2), nullable=True
    )
    # Empty when the pension is already being paid.
    pension_starts_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship("User", back_populates="accounts")

    @property
    def tax_treatment(self) -> TaxTreatment | None:
        return tax_treatment(self.account_type)

    def pension_income_on(self, day: date) -> Decimal:
        """Monthly pension being paid on a given day."""
        if (
            self.pension_monthly_amount is None
            or self.closed_on is not None
            or (self.pension_starts_on is not None and self.pension_starts_on > day)
        ):
            return Decimal("0")

        return self.pension_monthly_amount
