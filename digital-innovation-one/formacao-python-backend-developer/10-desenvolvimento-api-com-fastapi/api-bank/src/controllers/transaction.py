import bcrypt
import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from src.database import database
from src.models.account import accounts
from src.schemas.transaction import TransactionIn
from src.views.transaction import TransactionOut

router = APIRouter(prefix="/transaction")


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TransactionOut)
async def cadastro_transacao(transaction: TransactionIn):
    # 1. Busca o usuário no banco (trazendo todas as colunas da conta)
    query = sa.select(
                accounts.c.username,
                accounts.c.password,
            ).where(accounts.c.id == transaction.password)
    user = await database.fetch_one(query)

    # 2. Verifica se o usuário existe e se a senha confere
    # (Ajuste 'transaction.password' e 'user.password' para os nomes exatos dos seus campos)
    if not user or not bcrypt.checkpw(
        transaction.password.encode("utf-8"), user["password"].encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos",
        )
    # 3. Se passou daqui, o usuário está autenticado e você pode inserir a transação.


# Autenticação:
# - Verificar se existe o usuário informado no banco de dados
# - Verificar se a senha bate com a do usuário informado.

# Tipo de transação:
# Montar um condição de If para cada possibilidade
# Se depositar: + Valor do account_balance
# Se sacar: - Valor do account_balance

# Confirmar que o valor passado não é negativo.

# Atualizar novo saldo em conta


# Deposit - Add money in current
# Withdraw - reduce money in current

# username: str | None
# password: str
# transaction_type: str
# value: float
