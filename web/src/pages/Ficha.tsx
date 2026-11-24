import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { CircleAlert, ExternalLink } from 'lucide-react'
import { api } from '../api'
import { Badge } from '../components/Badge'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { SeloEixo, type Eixo } from './Acervo'

type Dados = {
  id: number; titulo: string; tipo?: { nome: string }; fonte?: { nome: string }; data_site?: string | null; data_obra?: string | null
  url_oficial?: string | null; data_conferencia_fonte?: string | null; eixos?: Eixo[]
  versoes: { id: number; numero: number; vigente: boolean; data_coleta: string }[]
  edicoes: { publicacao_id: number; titulo: string; edicao: string | null; data_obra: string | null; atual: boolean }[]
  leis_citadas: { numero: string | number; ano: number | null; paginas: number[]; trazida: boolean }[]
}
const data = (iso?: string | null) => (iso ? new Date(iso).toLocaleDateString('pt-BR', { timeZone: 'UTC' }) : '—')

export function Ficha() {
  const { id } = useParams()
  const [f, setF] = useState<Dados | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  useEffect(() => {
    setF(null); setErro(null)
    api<Dados>(`/publicacoes/${id}`).then(setF).catch((e: Error) => setErro(e.message))
  }, [id])

  if (erro) return <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível abrir a publicação" texto={erro} acao={<Link className="btn" to="/acervo">Voltar ao acervo</Link>} />
  if (!f) return <div className="carregando-tela"><Spinner grande /></div>
  const vigente = f.versoes.find((v) => v.vigente)
  const ler = (versaoId: number, pag: number) => `/ler/${versaoId}/${pag}?pub=${f.id}`

  return (
    <div className="pagina">
      <p><Link to="/acervo">← Acervo</Link></p>
      <h1>{f.titulo}</h1>
      {!!f.eixos?.length && <div className="chips">{f.eixos.map((e) => <SeloEixo key={e.id} eixo={e} />)}</div>}

      <section className="card ficha__bloco">
        <h2>Dados</h2>
        <dl className="ficha__dl">
          <dt>Tipo</dt><dd>{f.tipo?.nome ?? '—'}</dd>
          <dt>Fonte</dt><dd>{f.fonte?.nome ?? '—'}</dd>
          <dt>Data da obra</dt><dd className="mono">{data(f.data_obra)}</dd>
          <dt>Data no site</dt><dd className="mono">{data(f.data_site)}</dd>
          <dt>Conferido em</dt><dd className="mono">{data(f.data_conferencia_fonte)}</dd>
        </dl>
        <div className="resultado__acoes">
          {vigente && <Link className="btn btn--primario" to={ler(vigente.id, 1)}>Abrir PDF</Link>}
          {f.url_oficial && <a className="btn" href={f.url_oficial} target="_blank" rel="noopener noreferrer"><ExternalLink size={14} strokeWidth={1.5} aria-hidden="true" /> Fonte oficial</a>}
        </div>
      </section>

      <section className="ficha__bloco">
        <h2>Versões do arquivo</h2>
        <ul className="ficha__lista">
          {f.versoes.map((v) => (
            <li key={v.id}><Link to={ler(v.id, 1)}>Versão {v.numero}</Link> <span className="mono muted">coletada em {data(v.data_coleta)}</span> {v.vigente ? <Badge variante="vigente" /> : <Badge variante="anterior" />}</li>
          ))}
        </ul>
      </section>

      {f.edicoes.length > 1 && (
        <section className="ficha__bloco">
          <h2>Edições</h2>
          <ol className="linha-tempo">
            {f.edicoes.map((e) => (
              <li key={e.publicacao_id} aria-current={e.publicacao_id === f.id ? 'true' : undefined}>
                <span className="mono">{e.data_obra ? new Date(e.data_obra).getUTCFullYear() : '—'}</span>
                <Link to={`/acervo/${e.publicacao_id}`}>{e.edicao ? `${e.edicao}ª edição` : e.titulo}</Link>
                {e.atual && <Badge variante="vigente">Atual</Badge>}
              </li>
            ))}
          </ol>
        </section>
      )}

      <section className="ficha__bloco">
        <h2>Leis citadas</h2>
        {!f.leis_citadas.length ? <p className="muted">Nenhuma lei identificada nesta publicação.</p> : (
          <ul className="ficha__lista">
            {f.leis_citadas.map((l) => (
              <li key={`${l.numero}-${l.ano}`}>
                <strong>Lei {l.numero}{l.ano ? `/${l.ano}` : ''}</strong>{!l.trazida && <> <Badge variante="neutro">Texto não trazido</Badge></>}
                <span> p. {l.paginas.map((n, i) => (
                  <span key={n}>{i > 0 && ', '}{vigente ? <Link className="mono" to={ler(vigente.id, n)}>{n}</Link> : <span className="mono">{n}</span>}</span>
                ))}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
