"""Product names are unique ignoring case.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEX_NAME = "uq_products_name_lower"


def upgrade() -> None:
    op.create_index(INDEX_NAME, "products", [sa.text("lower(name)")], unique=True)


def downgrade() -> None:
    op.drop_index(INDEX_NAME, table_name="products")
