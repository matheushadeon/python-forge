from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    num_account: str
    username: str
    email: str
    account_balance: float
    created_at: datetime
    active: bool
