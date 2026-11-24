from alembic import context
from sqlalchemy import create_engine

import os

# A URL pode vir do chamador (testes apontam para psique_test); senão, a do owner.
url = context.config.get_main_option("sqlalchemy.url") or os.environ.get("DATABASE_URL_OWNER", "")
with create_engine(url).connect() as conn:
    context.configure(connection=conn)
    with context.begin_transaction():
        context.run_migrations()
