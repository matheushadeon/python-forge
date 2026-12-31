import sqlalchemy as sa
from src.database import metadata

transactions = sa.Table(
    "transactions",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("num_account", sa.String, nullable=False),
    sa.Column("transaction_type", sa.String, nullable=False),
    sa.Column("value", sa.DECIMAL, nullable=False),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    ),
)
