from typing import Literal, Optional
from pydantic import BaseModel, Field


class TripCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    participants: list[str] = Field(min_length=2)


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    base_paise: int = Field(gt=0)
    gst_percent: float = Field(ge=0, le=100)
    assignees: list[int] = Field(min_length=1)


class ExpenseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    paid_by: int
    split_type: Literal["equal", "subset", "itemized"]
    total_paise: Optional[int] = Field(default=None, gt=0)
    participant_ids: list[int] = []
    items: list[ItemIn] = []


class SettlementCreate(BaseModel):
    from_participant: int
    to_participant: int
    amount_paise: int = Field(gt=0)