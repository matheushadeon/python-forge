import sqlalchemy as sa
from src.database import metadata

accounts = sa.Table(
    "accounts",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("num_account", sa.String, nullable=True, unique=True),
    sa.Column("username", sa.String, nullable=False, unique=True),
    sa.Column("email", sa.String, nullable=False, unique=True),
    sa.Column("password", sa.String, nullable=False),
    sa.Column("account_balance", sa.Float, nullable=True),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    ),
    sa.Column("active", sa.Boolean, server_default=sa.true(), nullable=False),
)
