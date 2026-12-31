from datetime import datetime

from pydantic import BaseModel


class TransactionOut(BaseModel):
    id: int
    num_account: str
    transaction_type: str
    value: float
    new_account_balance: float
    created_at: datetime

class ExtractOut(BaseModel):
    id: int
    num_account: str
    transaction_type: str
    value: float
    created_at: datetime
