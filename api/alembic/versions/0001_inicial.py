"""schema inicial do Psique

Revision ID: 0001
"""
from alembic import op

revision = "0001"
down_revision = None

# SQL explícito: generated column, índices parciais, triggers e GRANTs não cabem no ORM.
DDL = """
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS btree_gin;

CREATE TEXT SEARCH CONFIGURATION pt_unaccent (COPY = portuguese);
ALTER TEXT SEARCH CONFIGURATION pt_unaccent
  ALTER MAPPING FOR hword, hword_part, word WITH unaccent, portuguese_stem;

CREATE TABLE fonte_emissora (id serial PRIMARY KEY, nome text NOT NULL UNIQUE, url text);
CREATE TABLE tipo_documento (id serial PRIMARY KEY, nome text NOT NULL UNIQUE);
CREATE TABLE obra (id serial PRIMARY KEY, titulo text NOT NULL);
CREATE TABLE categoria_fonte (id serial PRIMARY KEY, nome text NOT NULL UNIQUE);
CREATE TABLE eixo_tematico (id serial PRIMARY KEY, nome text NOT NULL UNIQUE);
CREATE TABLE etiqueta (id serial PRIMARY KEY, nome text NOT NULL UNIQUE);
CREATE TABLE municipio (
  id serial PRIMARY KEY, nome text NOT NULL, codigo_ibge varchar(7) UNIQUE,
  uf varchar(2) NOT NULL DEFAULT 'RS');

CREATE TABLE usuario (
  id serial PRIMARY KEY, nome text NOT NULL, email text NOT NULL, senha_hash text NOT NULL,
  perfil text NOT NULL CHECK (perfil IN
    ('estudante','profissional','curador','gestor','encarregado','admin')),
  municipio_id int REFERENCES municipio(id), municipio_texto text,
  ativo boolean NOT NULL DEFAULT true, criado_em timestamptz NOT NULL DEFAULT now());
CREATE UNIQUE INDEX usuario_email_lower ON usuario (lower(email));

CREATE TABLE publicacao (
  id serial PRIMARY KEY, titulo text NOT NULL,
  tipo_id int NOT NULL REFERENCES tipo_documento(id),
  fonte_id int NOT NULL REFERENCES fonte_emissora(id),
  url_oficial text, data_site date, data_obra text,
  data_conferencia_fonte date NOT NULL,
  obra_id int REFERENCES obra(id),
  edicao int NOT NULL DEFAULT 1, edicao_atual boolean NOT NULL DEFAULT true,
  arquivo_origem text UNIQUE);
CREATE INDEX publicacao_titulo_trgm ON publicacao USING gin (titulo gin_trgm_ops);

CREATE TABLE publicacao_categoria (
  publicacao_id int NOT NULL REFERENCES publicacao(id),
  categoria_id int NOT NULL REFERENCES categoria_fonte(id),
  PRIMARY KEY (publicacao_id, categoria_id));

CREATE TABLE versao_arquivo (
  id serial PRIMARY KEY, publicacao_id int NOT NULL REFERENCES publicacao(id),
  hash_sha256 varchar(64) NOT NULL UNIQUE, caminho text NOT NULL, tamanho_bytes bigint NOT NULL,
  vigente boolean NOT NULL, data_coleta timestamptz NOT NULL DEFAULT now());
CREATE UNIQUE INDEX versao_vigente_unica ON versao_arquivo (publicacao_id) WHERE vigente;

CREATE FUNCTION versao_bloqueia_delete() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'RN-N02: versão não vigente nunca é apagada'; END $$;
CREATE TRIGGER versao_sem_delete BEFORE DELETE ON versao_arquivo
  FOR EACH ROW EXECUTE FUNCTION versao_bloqueia_delete();

CREATE TABLE pagina (
  id serial PRIMARY KEY, versao_id int NOT NULL REFERENCES versao_arquivo(id),
  numero_pdf int NOT NULL, numero_impresso text, texto text NOT NULL,
  busca tsvector GENERATED ALWAYS AS (to_tsvector('pt_unaccent', texto)) STORED,
  vigente boolean NOT NULL,
  UNIQUE (versao_id, numero_pdf));
CREATE INDEX pagina_busca ON pagina USING gin (vigente, busca);

CREATE FUNCTION versao_propaga_vigente() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN UPDATE pagina SET vigente = NEW.vigente WHERE versao_id = NEW.id; RETURN NULL; END $$;
CREATE TRIGGER versao_vigente_propaga AFTER UPDATE OF vigente ON versao_arquivo
  FOR EACH ROW EXECUTE FUNCTION versao_propaga_vigente();

CREATE TABLE classificacao_eixo (
  id serial PRIMARY KEY, publicacao_id int NOT NULL REFERENCES publicacao(id),
  eixo_id int NOT NULL REFERENCES eixo_tematico(id),
  origem text NOT NULL CHECK (origem IN ('ia','curador')),
  situacao text NOT NULL CHECK (situacao IN ('sugerida','confirmada','rejeitada')),
  revisado_por int REFERENCES usuario(id), revisado_em timestamptz,
  UNIQUE (publicacao_id, eixo_id));

CREATE TABLE lei (
  id serial PRIMARY KEY, numero int NOT NULL, ano int NOT NULL,
  tipo_norma text NOT NULL DEFAULT 'Lei', ementa text, situacao_vigencia text,
  data_conferencia date, publicacao_id int REFERENCES publicacao(id),
  UNIQUE (tipo_norma, numero, ano));
CREATE TABLE citacao_lei (
  id serial PRIMARY KEY, lei_id int NOT NULL REFERENCES lei(id),
  pagina_id int NOT NULL REFERENCES pagina(id), UNIQUE (lei_id, pagina_id));

CREATE TABLE registro_consulta (
  id serial PRIMARY KEY, usuario_id int REFERENCES usuario(id),
  termo text NOT NULL, filtros jsonb, total_resultados int, duracao_ms int,
  perfil text, municipio_id int REFERENCES municipio(id),
  criado_em timestamptz NOT NULL DEFAULT now(),
  finalidade text NOT NULL DEFAULT 'estatística de uso e melhoria do acervo',
  prazo_guarda timestamptz NOT NULL DEFAULT now() + interval '90 days',
  anonimizado boolean NOT NULL DEFAULT false);

CREATE TABLE lista_leitura (
  id serial PRIMARY KEY, usuario_id int NOT NULL REFERENCES usuario(id),
  nome varchar(60) NOT NULL, criado_em timestamptz NOT NULL DEFAULT now());
CREATE TABLE trecho_salvo (
  id serial PRIMARY KEY, lista_id int NOT NULL REFERENCES lista_leitura(id) ON DELETE CASCADE,
  pagina_id int NOT NULL REFERENCES pagina(id), inicio int NOT NULL, fim int NOT NULL,
  etiqueta_id int REFERENCES etiqueta(id), criado_em timestamptz NOT NULL DEFAULT now());
CREATE TABLE log_acesso_dados (
  id serial PRIMARY KEY, usuario_id int NOT NULL REFERENCES usuario(id),
  acao text NOT NULL, recurso text, criado_em timestamptz NOT NULL DEFAULT now());

INSERT INTO etiqueta (nome) VALUES ('citar'),('rever'),('importante'),('dúvida'),('ler depois');

GRANT USAGE ON SCHEMA public TO psique_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO psique_app;
REVOKE UPDATE ON versao_arquivo, pagina, log_acesso_dados FROM psique_app;
GRANT DELETE ON lista_leitura, trecho_salvo, registro_consulta TO psique_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO psique_app;
"""


def upgrade():
    op.execute(DDL)


def downgrade():
    op.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
