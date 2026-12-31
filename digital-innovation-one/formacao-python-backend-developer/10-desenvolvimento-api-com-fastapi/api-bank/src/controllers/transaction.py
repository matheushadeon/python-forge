from decimal import Decimal

import bcrypt
import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, status
from src.database import database
from src.models.account import accounts
from src.models.transaction import transactions
from src.schemas.transaction import TransactionIn
from src.security import login_required
from src.views.transaction import ExtractOut, TransactionOut

router = APIRouter(prefix="/transaction", dependencies=[Depends(login_required)])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TransactionOut)
async def make_transaction(transaction: TransactionIn):

    # USER AUTHENTICATION
    query = sa.select(
        accounts.c.username,
        accounts.c.password,
        accounts.c.num_account,
        accounts.c.account_balance,
    ).where(accounts.c.username == transaction.username)
    user = await database.fetch_one(query)

    if not user or not bcrypt.checkpw(
        transaction.password.encode("utf-8"), user["password"].encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos",
        )

    # VALUE VALIDATION
    if transaction.value <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="O valor da transação deve ser maior que zero.",
        )

    # DEPOSIT - Add money in current
    if transaction.transaction_type == "Deposit":
        async with database.transaction():
            # Atualiza o saldo diretamente no banco
            update_query = (
                sa.update(accounts)
                .where(accounts.c.num_account == user["num_account"])
                .values(account_balance=accounts.c.account_balance + transaction.value)
            )
            await database.execute(update_query)

            # Recupera o saldo atualizado
            balance_query = sa.select(accounts.c.account_balance).where(
                accounts.c.num_account == user["num_account"]
            )
            account = await database.fetch_one(balance_query)

            if account is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conta não encontrada.",
                )

            # Registra a transação
            insert_query = transactions.insert().values(
                num_account=user["num_account"],
                transaction_type=transaction.transaction_type,
                value=transaction.value,
            )
            await database.execute(insert_query)

            # Recupera a transação recém-criada
            select_query = (
                sa.select(transactions)
                .where(transactions.c.num_account == user["num_account"])
                .order_by(transactions.c.id.desc())
                .limit(1)
            )
            effective_transaction = await database.fetch_one(select_query)

            if effective_transaction is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conta não encontrada.",
                )

            created = {
                "id": effective_transaction["id"],
                "num_account": effective_transaction["num_account"],
                "transaction_type": effective_transaction["transaction_type"],
                "value": effective_transaction["value"],
                "new_account_balance": account["account_balance"],
                "created_at": effective_transaction["created_at"],
            }

            return TransactionOut.model_validate(created)

    # WITHDRAW - Withdraw - reduce money in current
    elif transaction.transaction_type == "Withdraw":
        query_value = sa.select(accounts).where(
            accounts.c.num_account == user["num_account"]
        )

        account_value = await database.fetch_one(query_value)

        if account_value is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conta não encontrada.",
            )

        if transaction.value > Decimal(account_value["account_balance"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Saldo em conta insuficiente!",
            )
        else:
            # Atualiza o saldo diretamente no banco
            update_query = (
                sa.update(accounts)
                .where(accounts.c.num_account == user["num_account"])
                .values(account_balance=accounts.c.account_balance - transaction.value)
            )
            await database.execute(update_query)

        # Recupera o saldo atualizado
        balance_query = sa.select(accounts.c.account_balance).where(
            accounts.c.num_account == user["num_account"]
        )
        account = await database.fetch_one(balance_query)

        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conta não encontrada.",
            )

        # Registra a transação
        insert_query = transactions.insert().values(
            num_account=user["num_account"],
            transaction_type=transaction.transaction_type,
            value=transaction.value,
        )
        await database.execute(insert_query)

        # Recupera a transação recém-criada
        select_query = (
            sa.select(transactions)
            .where(transactions.c.num_account == user["num_account"])
            .order_by(transactions.c.id.desc())
            .limit(1)
        )
        effective_transaction = await database.fetch_one(select_query)

        if effective_transaction is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conta não encontrada.",
            )

        created = {
            "id": effective_transaction["id"],
            "num_account": effective_transaction["num_account"],
            "transaction_type": effective_transaction["transaction_type"],
            "value": effective_transaction["value"],
            "new_account_balance": account["account_balance"],
            "created_at": effective_transaction["created_at"],
        }

        return TransactionOut.model_validate(created)

    # INVALID TRANSACTION TYPE - It will cover the methods permitted within the system.
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tipo de transação inválido.",
        )


@router.get("/extract/{username}", response_model=list[ExtractOut])
async def read_extract(username: str):

    select_user = sa.select(accounts).where(accounts.c.username == username)
    user = await database.fetch_one(select_user)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"O usuário {username} não está cadastrado.",
        )

    query = (
        sa.select(transactions)
        .where(transactions.c.num_account == user["num_account"])
        .order_by(transactions.c.id.desc())
    )
    return await database.fetch_all(query)
