import bcrypt
import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from src.database import database
from src.models.account import accounts
from src.schemas.account import AccountIn
from src.views.account import AccountOut

router = APIRouter(prefix="/account")


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=AccountOut)
async def create_user(user: AccountIn) -> AccountOut:
    password_hash = hash_password(user.password)

    async with database.transaction():
        # 1. Insere o usuário.
        insert_query = accounts.insert().values(
            num_account=None,
            username=user.username,
            email=user.email,
            password=password_hash,
            account_balance=0
        )

        user_id = await database.execute(insert_query)

        # 2. Gera o número da conta.
        num_account = f"ACC-{user_id:06d}"

        # 3. Atualiza o número da conta.
        update_query = (
            sa.update(accounts)
            .where(accounts.c.id == user_id)
            .values(num_account=num_account)
        )

        await database.execute(update_query)

        # 4. Busca o registro atualizado.
        select_query = sa.select(
            accounts.c.id,
            accounts.c.num_account,
            accounts.c.username,
            accounts.c.email,
            accounts.c.account_balance,
            accounts.c.created_at,
            accounts.c.active
        ).where(accounts.c.id == user_id)

        created = await database.fetch_one(select_query)

        # 5. Garante que o registro existe.
        if created is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erro ao recuperar a conta criada.",
            )

        # 6. Valida e converte para o modelo de saída.
        return AccountOut.model_validate(created)


@router.get("/search-user", response_model="")
async def read():
    pass


@router.get("/user-report", response_model="")
async def read_all_user():
    pass


@router.patch("/update", response_model="")
async def update_user():
    pass


@router.delete("/delete-account", response_model="")
async def delete_user():
    pass
