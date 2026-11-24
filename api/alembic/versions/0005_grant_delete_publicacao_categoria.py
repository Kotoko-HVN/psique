"""psique_app reescreve categorias da publicação (curadoria)

Revision ID: 0005
"""
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade():
    op.execute("GRANT DELETE ON publicacao_categoria TO psique_app")


def downgrade():
    op.execute("REVOKE DELETE ON publicacao_categoria FROM psique_app")
