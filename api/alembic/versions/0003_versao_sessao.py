"""usuario.versao_sessao: invalida cookies ao trocar perfil ou desativar

Revision ID: 0003
"""
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("ALTER TABLE usuario ADD COLUMN versao_sessao int NOT NULL DEFAULT 1")


def downgrade():
    op.execute("ALTER TABLE usuario DROP COLUMN versao_sessao")
