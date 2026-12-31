from contextlib import asynccontextmanager

from fastapi import FastAPI
from src.controllers import account, transaction, auth
from src.database import database, engine, metadata


@asynccontextmanager
async def lifespan(app: FastAPI):
    from src.models.account import accounts  # noqa

    await database.connect()
    metadata.create_all(engine)
    yield
    await database.disconnect()


app = FastAPI(lifespan=lifespan)
app.include_router(account.router)
app.include_router(transaction.router)
app.include_router(auth.router)
