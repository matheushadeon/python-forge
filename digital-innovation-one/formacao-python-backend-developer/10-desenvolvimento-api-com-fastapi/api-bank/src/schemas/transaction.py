from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class TransactionIn(BaseModel):
    username: str | None
    password: str
    transaction_type: Literal["Deposit", "Withdraw"]
    value: Decimal = Field(gt=0, decimal_places=2)
