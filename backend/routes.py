import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Trip, Participant, Expense, ExpenseShare, ExpenseItem, Settlement
from .schemas import TripCreate, ExpenseCreate, SettlementCreate
from .logic.splitting import split_equal, split_itemized
from .logic.balances import calculate_balances
from .logic.settle import minimum_transfers

router = APIRouter(prefix="/api")


def get_trip(code: str, db: Session) -> Trip:
    trip = db.scalar(select(Trip).where(Trip.share_code == code.upper()))
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip


def trip_to_dict(trip: Trip) -> dict:
    return {
        "id": trip.id,
        "name": trip.name,
        "share_code": trip.share_code,
        "participants": [{"id": p.id, "name": p.name} for p in trip.participants],
    }


def compute_balances(trip: Trip) -> dict:
    expenses = [
        {
            "paid_by": e.paid_by,
            "total_paise": e.total_paise,
            "shares": {s.participant_id: s.share_paise for s in e.shares},
        }
        for e in trip.expenses
    ]
    settlements = [
        {"from": s.from_participant, "to": s.to_participant, "amount_paise": s.amount_paise}
        for s in trip.settlements
    ]
    ids = [p.id for p in trip.participants]
    return calculate_balances(ids, expenses, settlements)


@router.post("/trips")
def create_trip(data: TripCreate, db: Session = Depends(get_db)):
    names = [n.strip() for n in data.participants if n.strip()]
    if len(names) < 2:
        raise HTTPException(400, "Add at least 2 friends")
    if len({n.lower() for n in names}) != len(names):
        raise HTTPException(400, "Friend names must be different")

    code = secrets.token_hex(3).upper()
    while db.scalar(select(Trip).where(Trip.share_code == code)):
        code = secrets.token_hex(3).upper()

    trip = Trip(name=data.name.strip(), share_code=code)
    trip.participants = [Participant(name=n) for n in names]
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip_to_dict(trip)


@router.get("/trips/{code}")
def read_trip(code: str, db: Session = Depends(get_db)):
    return trip_to_dict(get_trip(code, db))


@router.post("/trips/{code}/expenses")
def add_expense(code: str, data: ExpenseCreate, db: Session = Depends(get_db)):
    trip = get_trip(code, db)
    valid_ids = {p.id for p in trip.participants}

    if data.paid_by not in valid_ids:
        raise HTTPException(400, "Payer is not part of this trip")

    items_to_save = []
    try:
        if data.split_type == "itemized":
            if not data.items:
                raise HTTPException(400, "Add at least one item")
            for item in data.items:
                if not set(item.assignees) <= valid_ids:
                    raise HTTPException(400, "Item assigned to unknown friend")
            items_to_save = data.items
            shares, total = split_itemized([
                {"base_paise": i.base_paise, "gst_percent": i.gst_percent, "assignees": list(dict.fromkeys(i.assignees))}
                for i in data.items
            ])
        else:
            if data.total_paise is None:
                raise HTTPException(400, "Amount is required")
            if data.split_type == "equal":
                people = [p.id for p in trip.participants]
            else:
                people = list(dict.fromkeys(data.participant_ids))
                if not people:
                    raise HTTPException(400, "Select at least one friend")
                if not set(people) <= valid_ids:
                    raise HTTPException(400, "Unknown friend selected")
            total = data.total_paise
            shares = split_equal(total, people)
    except ValueError as err:
        raise HTTPException(400, str(err))

    expense = Expense(
        trip_id=trip.id,
        title=data.title.strip(),
        paid_by=data.paid_by,
        total_paise=total,
        split_type=data.split_type,
    )
    expense.shares = [ExpenseShare(participant_id=pid, share_paise=amt) for pid, amt in shares.items()]
    expense.items = [
        ExpenseItem(name=i.name, base_paise=i.base_paise, gst_percent=i.gst_percent, assignee_ids=i.assignees)
        for i in items_to_save
    ]
    db.add(expense)
    db.commit()
    return {"id": expense.id, "total_paise": total}


@router.get("/trips/{code}/expenses")
def list_expenses(code: str, db: Session = Depends(get_db)):
    trip = get_trip(code, db)
    names = {p.id: p.name for p in trip.participants}
    return [
        {
            "id": e.id,
            "title": e.title,
            "paid_by": e.paid_by,
            "paid_by_name": names[e.paid_by],
            "total_paise": e.total_paise,
            "split_type": e.split_type,
            "created_at": e.created_at.isoformat(),
            "shares": [
                {"participant_id": s.participant_id, "name": names[s.participant_id], "share_paise": s.share_paise}
                for s in e.shares
            ],
            "items": [
                {"name": i.name, "base_paise": i.base_paise, "gst_percent": i.gst_percent}
                for i in e.items
            ],
        }
        for e in trip.expenses
    ]


@router.delete("/trips/{code}/expenses/{expense_id}")
def delete_expense(code: str, expense_id: int, db: Session = Depends(get_db)):
    trip = get_trip(code, db)
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.trip_id == trip.id))
    if expense is None:
        raise HTTPException(404, "Expense not found")
    db.delete(expense)
    db.commit()
    return {"deleted": expense_id}


@router.get("/trips/{code}/balances")
def get_balances(code: str, db: Session = Depends(get_db)):
    trip = get_trip(code, db)
    balances = compute_balances(trip)
    rows = [
        {"id": p.id, "name": p.name, **balances[p.id]}
        for p in trip.participants
    ]
    return {
        "total_paise": sum(e.total_paise for e in trip.expenses),
        "balances": rows,
    }


@router.get("/trips/{code}/settlements")
def get_settlements(code: str, db: Session = Depends(get_db)):
    trip = get_trip(code, db)
    names = {p.id: p.name for p in trip.participants}
    balances = compute_balances(trip)
    nets = {pid: b["net"] for pid, b in balances.items()}
    suggested = [
        {**t, "from_name": names[t["from"]], "to_name": names[t["to"]]}
        for t in minimum_transfers(nets)
    ]
    recorded = [
        {
            "id": s.id,
            "from_name": names[s.from_participant],
            "to_name": names[s.to_participant],
            "amount_paise": s.amount_paise,
            "created_at": s.created_at.isoformat(),
        }
        for s in trip.settlements
    ]
    return {"suggested": suggested, "recorded": recorded}


@router.post("/trips/{code}/settlements")
def record_settlement(code: str, data: SettlementCreate, db: Session = Depends(get_db)):
    trip = get_trip(code, db)
    valid_ids = {p.id for p in trip.participants}
    if data.from_participant not in valid_ids or data.to_participant not in valid_ids:
        raise HTTPException(400, "Unknown friend")
    if data.from_participant == data.to_participant:
        raise HTTPException(400, "Payer and receiver must be different")
    db.add(Settlement(
        trip_id=trip.id,
        from_participant=data.from_participant,
        to_participant=data.to_participant,
        amount_paise=data.amount_paise,
    ))
    db.commit()
    return {"ok": True}