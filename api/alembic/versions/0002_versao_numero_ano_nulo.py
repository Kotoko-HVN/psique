"""numero da versão e lei.ano opcional

Revision ID: 0002
"""
from alembic import op

revision = "0002"
down_revision = "0001"

DDL = """
ALTER TABLE versao_arquivo ADD COLUMN numero int;
UPDATE versao_arquivo v SET numero = s.n FROM (
  SELECT id, row_number() OVER (PARTITION BY publicacao_id ORDER BY id) AS n
  FROM versao_arquivo) s WHERE s.id = v.id;
ALTER TABLE versao_arquivo ALTER COLUMN numero SET NOT NULL;
ALTER TABLE versao_arquivo ADD CONSTRAINT versao_publicacao_numero UNIQUE (publicacao_id, numero);

ALTER TABLE lei ALTER COLUMN ano DROP NOT NULL;
UPDATE lei SET ano = NULL WHERE ano = 0;
"""


def upgrade():
    op.execute(DDL)


def downgrade():
    op.execute("""
UPDATE lei SET ano = 0 WHERE ano IS NULL;
ALTER TABLE lei ALTER COLUMN ano SET NOT NULL;
ALTER TABLE versao_arquivo DROP CONSTRAINT versao_publicacao_numero;
ALTER TABLE versao_arquivo DROP COLUMN numero;""")
