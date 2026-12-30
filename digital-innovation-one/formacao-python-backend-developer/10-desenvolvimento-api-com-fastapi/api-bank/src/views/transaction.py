from datetime import datetime

from pydantic import BaseModel


class TransactionOut(BaseModel):
    id: int
    num_account: int
    transaction_type: str
    value: float
    new_account_balance: float
    effective_date: datetime
