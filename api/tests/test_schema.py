import pytest
from app.models import recalcular_edicao_atual
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError


def test_uma_versao_vigente_por_publicacao(db, fabrica):
    pub = fabrica.publicacao()
    fabrica.versao(pub, vigente=True)
    with pytest.raises(IntegrityError):
        fabrica.versao(pub, vigente=True)


def test_versao_nao_pode_ser_apagada(db, fabrica):
    v = fabrica.versao(fabrica.publicacao(), vigente=False)
    with pytest.raises(DBAPIError, match="RN-N02"):
        db.execute(text("DELETE FROM versao_arquivo WHERE id = :i"), {"i": v.id})


def test_busca_ignora_acento(db, fabrica):
    v = fabrica.versao(fabrica.publicacao())
    pg = fabrica.pagina(v, "O SIGILO profissional")
    achou = db.execute(
        text("SELECT 1 FROM pagina WHERE id = :i AND busca @@ websearch_to_tsquery('pt_unaccent', 'sigílo')"),
        {"i": pg.id}).scalar()
    assert achou == 1


def test_vigente_propaga_para_paginas(db, fabrica):
    v = fabrica.versao(fabrica.publicacao(), vigente=True)
    pg = fabrica.pagina(v, "texto")
    db.execute(text("UPDATE versao_arquivo SET vigente = false WHERE id = :i"), {"i": v.id})
    assert db.execute(text("SELECT vigente FROM pagina WHERE id = :i"), {"i": pg.id}).scalar() is False


def test_app_role_sem_delete_em_publicacao(engine, url_app):
    eng = create_engine(url_app)
    try:
        with eng.connect() as c, pytest.raises(DBAPIError) as e:
            c.execute(text("DELETE FROM publicacao"))
        assert e.value.orig.sqlstate == "42501"  # insufficient_privilege
    finally:
        eng.dispose()


def test_recalcular_edicao_atual_so_a_maior(db, fabrica):
    obra = fabrica.obra()
    a = fabrica.publicacao(obra_id=obra.id, edicao=1)
    b = fabrica.publicacao(obra_id=obra.id, edicao=2)
    recalcular_edicao_atual(db, obra.id)
    db.refresh(a), db.refresh(b)
    assert (a.edicao_atual, b.edicao_atual) == (False, True)
