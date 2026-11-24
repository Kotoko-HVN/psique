from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

K_MINIMO = 5   # usuários distintos por município
K_TERMO = 3    # usuários distintos por termo


def anonimizar_vencidos(db: Session, agora: datetime | None = None) -> int:
    """Desvincula o usuário e trunca o horário das consultas com prazo de guarda vencido."""
    r = db.execute(text(
        "UPDATE registro_consulta SET usuario_id = NULL, anonimizado = true, "
        "criado_em = date_trunc('day', criado_em), prazo_guarda = date_trunc('day', prazo_guarda) "
        "WHERE prazo_guarda < :agora AND NOT anonimizado"),
        {"agora": agora or datetime.now(timezone.utc)})
    db.commit()
    return r.rowcount


def uso(db: Session, dias: int) -> dict:
    """Agregados do painel: nunca expõe usuario_id; aplica k-anonimato em município e termo."""
    p = {"dias": dias, "k": K_MINIMO, "kt": K_TERMO}
    desde = "criado_em >= now() - make_interval(days => :dias)"
    por_dia = db.execute(text(
        f"SELECT date_trunc('day', criado_em)::date AS dia, count(*) AS total "
        f"FROM registro_consulta WHERE {desde} GROUP BY 1 ORDER BY 1"), p).mappings().all()
    termos = db.execute(text(
        f"SELECT lower(termo) AS termo, count(*) AS total FROM registro_consulta "
        f"WHERE {desde} GROUP BY 1 HAVING count(DISTINCT usuario_id) >= :kt "
        f"ORDER BY total DESC, termo LIMIT 20"), p).mappings().all()
    perfis = db.execute(text(
        f"SELECT CASE WHEN count(DISTINCT usuario_id) >= :k THEN coalesce(perfil, 'desconhecido') "
        f"ELSE 'Outros' END AS perfil, count(*) AS total "
        f"FROM registro_consulta WHERE {desde} GROUP BY coalesce(perfil, 'desconhecido')"), p).all()
    por_perfil: dict[str, int] = {}
    for nome, total in perfis:  # perfis com poucos usuários somam em "Outros"
        por_perfil[nome] = por_perfil.get(nome, 0) + total
    # município com poucos usuários (ou consulta anonimizada, sem usuário) vira "Outros"
    muni = db.execute(text(
        f"SELECT CASE WHEN count(DISTINCT r.usuario_id) >= :k THEN coalesce(mu.nome, 'Outros') "
        f"ELSE 'Outros' END AS municipio, count(*) AS total "
        f"FROM registro_consulta r LEFT JOIN municipio mu ON mu.id = r.municipio_id "
        f"WHERE r.{desde} GROUP BY mu.id, mu.nome"), p).all()
    soma: dict[str, int] = {}
    for nome, total in muni:
        soma[nome] = soma.get(nome, 0) + total
    return {"buscas_por_dia": [dict(x) for x in por_dia], "termos_top": [dict(x) for x in termos],
            "por_perfil": [{"perfil": k, "total": v} for k, v in
                          sorted(por_perfil.items(), key=lambda kv: -kv[1])],
            "por_municipio": [{"municipio": k, "total": v} for k, v in
                              sorted(soma.items(), key=lambda kv: -kv[1])]}
