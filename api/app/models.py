from datetime import date, datetime

from sqlalchemy import (BigInteger, Boolean, Computed, Date, DateTime, ForeignKey, Integer, String,
                        Text, UniqueConstraint, func, text, update)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


def _fk(alvo, nulo=False, **kw):
    return mapped_column(ForeignKey(alvo, **kw), nullable=nulo)


class FonteEmissora(Base):
    __tablename__ = "fonte_emissora"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text, unique=True)
    url: Mapped[str | None] = mapped_column(Text)


class TipoDocumento(Base):
    __tablename__ = "tipo_documento"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text, unique=True)


class Obra(Base):
    __tablename__ = "obra"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(Text)


class Publicacao(Base):
    __tablename__ = "publicacao"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(Text)
    tipo_id: Mapped[int] = _fk("tipo_documento.id")
    fonte_id: Mapped[int] = _fk("fonte_emissora.id")
    url_oficial: Mapped[str | None] = mapped_column(Text)
    data_site: Mapped[date | None] = mapped_column(Date)
    data_obra: Mapped[str | None] = mapped_column(Text)  # ano ou data (RN-N04)
    data_conferencia_fonte: Mapped[date] = mapped_column(Date)
    obra_id: Mapped[int | None] = _fk("obra.id", nulo=True)
    edicao: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    edicao_atual: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    arquivo_origem: Mapped[str | None] = mapped_column(Text, unique=True)  # nome do PDF no catálogo


class CategoriaFonte(Base):
    __tablename__ = "categoria_fonte"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text, unique=True)


class PublicacaoCategoria(Base):
    __tablename__ = "publicacao_categoria"
    publicacao_id: Mapped[int] = mapped_column(ForeignKey("publicacao.id"), primary_key=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria_fonte.id"), primary_key=True)


class VersaoArquivo(Base):
    __tablename__ = "versao_arquivo"
    __table_args__ = (UniqueConstraint("publicacao_id", "numero"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    publicacao_id: Mapped[int] = _fk("publicacao.id")
    numero: Mapped[int] = mapped_column(Integer)
    hash_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    caminho: Mapped[str] = mapped_column(Text)
    tamanho_bytes: Mapped[int] = mapped_column(BigInteger)
    vigente: Mapped[bool] = mapped_column(Boolean)
    data_coleta: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Pagina(Base):
    __tablename__ = "pagina"
    __table_args__ = (UniqueConstraint("versao_id", "numero_pdf"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    versao_id: Mapped[int] = _fk("versao_arquivo.id")
    numero_pdf: Mapped[int] = mapped_column(Integer)
    numero_impresso: Mapped[str | None] = mapped_column(Text)
    texto: Mapped[str] = mapped_column(Text)
    busca = mapped_column(TSVECTOR, Computed("to_tsvector('pt_unaccent', texto)", persisted=True))
    vigente: Mapped[bool] = mapped_column(Boolean)


class EixoTematico(Base):
    __tablename__ = "eixo_tematico"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text, unique=True)
    descricao: Mapped[str | None] = mapped_column(Text)


class Municipio(Base):
    __tablename__ = "municipio"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text)
    codigo_ibge: Mapped[str | None] = mapped_column(String(7), unique=True)
    uf: Mapped[str] = mapped_column(String(2), default="RS", server_default="RS")


class Usuario(Base):
    __tablename__ = "usuario"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text)
    email: Mapped[str] = mapped_column(Text)  # único por lower(email): índice na migração
    senha_hash: Mapped[str] = mapped_column(Text)
    perfil: Mapped[str] = mapped_column(Text)
    municipio_id: Mapped[int | None] = _fk("municipio.id", nulo=True)
    municipio_texto: Mapped[str | None] = mapped_column(Text)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    versao_sessao: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ClassificacaoEixo(Base):
    __tablename__ = "classificacao_eixo"
    __table_args__ = (UniqueConstraint("publicacao_id", "eixo_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    publicacao_id: Mapped[int] = _fk("publicacao.id")
    eixo_id: Mapped[int] = _fk("eixo_tematico.id")
    origem: Mapped[str] = mapped_column(Text)
    situacao: Mapped[str] = mapped_column(Text)
    revisado_por: Mapped[int | None] = _fk("usuario.id", nulo=True)
    revisado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Lei(Base):
    __tablename__ = "lei"
    __table_args__ = (UniqueConstraint("tipo_norma", "numero", "ano"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    numero: Mapped[int] = mapped_column(Integer)
    ano: Mapped[int | None] = mapped_column(Integer)
    tipo_norma: Mapped[str] = mapped_column(Text, default="Lei", server_default="Lei")
    ementa: Mapped[str | None] = mapped_column(Text)
    situacao_vigencia: Mapped[str | None] = mapped_column(Text)
    data_conferencia: Mapped[date | None] = mapped_column(Date)
    publicacao_id: Mapped[int | None] = _fk("publicacao.id", nulo=True)


class CitacaoLei(Base):
    __tablename__ = "citacao_lei"
    __table_args__ = (UniqueConstraint("lei_id", "pagina_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    lei_id: Mapped[int] = _fk("lei.id")
    pagina_id: Mapped[int] = _fk("pagina.id")


class RegistroConsulta(Base):
    __tablename__ = "registro_consulta"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = _fk("usuario.id", nulo=True)
    termo: Mapped[str] = mapped_column(Text)
    filtros: Mapped[dict | None] = mapped_column(JSONB)
    total_resultados: Mapped[int | None] = mapped_column(Integer)
    duracao_ms: Mapped[int | None] = mapped_column(Integer)
    perfil: Mapped[str | None] = mapped_column(Text)
    municipio_id: Mapped[int | None] = _fk("municipio.id", nulo=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finalidade: Mapped[str] = mapped_column(
        Text, server_default="estatística de uso e melhoria do acervo")
    prazo_guarda: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now() + interval '90 days'"))
    anonimizado: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class ListaLeitura(Base):
    __tablename__ = "lista_leitura"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = _fk("usuario.id")
    nome: Mapped[str] = mapped_column(String(60))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Etiqueta(Base):
    __tablename__ = "etiqueta"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(Text, unique=True)


class TrechoSalvo(Base):
    __tablename__ = "trecho_salvo"
    id: Mapped[int] = mapped_column(primary_key=True)
    lista_id: Mapped[int] = _fk("lista_leitura.id", ondelete="CASCADE")
    pagina_id: Mapped[int] = _fk("pagina.id")
    inicio: Mapped[int] = mapped_column(Integer)
    fim: Mapped[int] = mapped_column(Integer)
    etiqueta_id: Mapped[int | None] = _fk("etiqueta.id", nulo=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LogAcessoDados(Base):
    __tablename__ = "log_acesso_dados"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = _fk("usuario.id")
    acao: Mapped[str] = mapped_column(Text)
    recurso: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


def recalcular_edicao_atual(db: Session, obra_id: int | None) -> None:
    """Só a maior edição da obra fica como atual (RF-N11). Sem obra, nada a fazer."""
    if obra_id is None:
        return
    maior = db.query(func.max(Publicacao.edicao)).filter(Publicacao.obra_id == obra_id).scalar()
    db.execute(update(Publicacao).where(Publicacao.obra_id == obra_id)
               .values(edicao_atual=(Publicacao.edicao == maior)))
