import bcrypt
import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from src.database import database
from src.models.account import accounts
from src.schemas.auth import LoginIn
from src.security import sign_jwt
from src.views.auth import LoginOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginOut)
async def login(data: LoginIn):

    # USER AUTHENTICATION
    query = sa.select(
        accounts.c.username,
        accounts.c.password,
    ).where(accounts.c.username == data.username)
    user = await database.fetch_one(query)

    if not user or not bcrypt.checkpw(
        data.password.encode("utf-8"), user["password"].encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos",
        )

    return sign_jwt(username=data.username)
