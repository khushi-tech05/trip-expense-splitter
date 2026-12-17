from datetime import datetime, timezone
from sqlalchemy import String, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def now():
    return datetime.now(timezone.utc)


class Trip(Base):
    __tablename__ = "trips"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    share_code: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    participants = relationship("Participant", cascade="all, delete-orphan", order_by="Participant.id")
    expenses = relationship("Expense", cascade="all, delete-orphan", order_by="Expense.id.desc()")
    settlements = relationship("Settlement", cascade="all, delete-orphan", order_by="Settlement.id.desc()")


class Participant(Base):
    __tablename__ = "participants"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    name: Mapped[str] = mapped_column(String(50))


class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    title: Mapped[str] = mapped_column(String(100))
    paid_by: Mapped[int] = mapped_column(ForeignKey("participants.id"))
    total_paise: Mapped[int]
    split_type: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    shares = relationship("ExpenseShare", cascade="all, delete-orphan")
    items = relationship("ExpenseItem", cascade="all, delete-orphan")


class ExpenseShare(Base):
    __tablename__ = "expense_shares"
    id: Mapped[int] = mapped_column(primary_key=True)
    expense_id: Mapped[int] = mapped_column(ForeignKey("expenses.id"))
    participant_id: Mapped[int] = mapped_column(ForeignKey("participants.id"))
    share_paise: Mapped[int]


class ExpenseItem(Base):
    __tablename__ = "expense_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    expense_id: Mapped[int] = mapped_column(ForeignKey("expenses.id"))
    name: Mapped[str] = mapped_column(String(100))
    base_paise: Mapped[int]
    gst_percent: Mapped[float]
    assignee_ids: Mapped[list] = mapped_column(JSON)


class Settlement(Base):
    __tablename__ = "settlements"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    from_participant: Mapped[int] = mapped_column(ForeignKey("participants.id"))
    to_participant: Mapped[int] = mapped_column(ForeignKey("participants.id"))
    amount_paise: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)