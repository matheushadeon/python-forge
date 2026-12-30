from pydantic import BaseModel


class TransactionIn(BaseModel):
    username: str | None
    password: str
    transaction_type: str
    value: float
