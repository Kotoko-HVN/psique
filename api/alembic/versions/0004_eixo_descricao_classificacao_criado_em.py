"""eixo_tematico.descricao e classificacao_eixo.criado_em

Revision ID: 0004
"""
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    op.execute("ALTER TABLE eixo_tematico ADD COLUMN descricao text")
    op.execute("ALTER TABLE classificacao_eixo ADD COLUMN criado_em timestamptz NOT NULL DEFAULT now()")


def downgrade():
    op.execute("ALTER TABLE classificacao_eixo DROP COLUMN criado_em")
    op.execute("ALTER TABLE eixo_tematico DROP COLUMN descricao")
