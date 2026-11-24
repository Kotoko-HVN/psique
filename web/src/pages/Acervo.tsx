import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { CircleAlert, Library } from 'lucide-react'
import { api } from '../api'
import { Badge } from '../components/Badge'
import { Button, Input } from '../components/ui'
import { Empty } from '../components/Empty'
import { FiltrosBusca, type Filtros } from '../components/FiltrosBusca'

export type Eixo = { id: number; nome: string; origem: string; situacao: string }
type Pub = {
  id: number; titulo: string; tipo?: { nome: string }; fonte?: { nome: string }; paginas?: number; edicao?: string | null
  eh_edicao_atual?: boolean; eixos?: Eixo[]; categorias?: { id: number; nome: string }[]
}

/** Eixo sugerido pela IA e ainda não revisado aparece tracejado; confirmado pela curadoria, sólido. */
export function SeloEixo({ eixo }: { eixo: Eixo }) {
  const curador = eixo.origem === 'curador' || eixo.situacao === 'confirmada'
  return <Badge variante={curador ? 'curador' : 'ia'} title={curador ? 'Confirmado pela curadoria' : 'IA (não revisado)'}>{eixo.nome}{curador ? '' : ' · IA (não revisado)'}</Badge>
}

export function Acervo() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''
  const f: Filtros = { eixo: params.get('eixo') ?? '', categoria: params.get('categoria') ?? '', tipo: params.get('tipo') ?? '', fonte: params.get('fonte') ?? '', anteriores: false }
  const [texto, setTexto] = useState(q)
  const [lista, setLista] = useState<Pub[] | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  function atualizar(m: Record<string, string>) {
    const p = new URLSearchParams(params)
    for (const [k, v] of Object.entries(m)) v ? p.set(k, v) : p.delete(k)
    setParams(p, { replace: true })
  }
  useEffect(() => {
    if (texto === q) return
    const t = setTimeout(() => atualizar({ q: texto.trim() }), 250)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [texto])
  useEffect(() => {
    const ctl = new AbortController()
    setLista(null); setErro(null)
    api<Pub[]>(`/publicacoes?${params}`, { signal: ctl.signal }).then(setLista).catch((e: Error) => e.name !== 'AbortError' && setErro(e.message))
    return () => ctl.abort()
  }, [params])

  return (
    <div className="pagina">
      <h1>Acervo</h1>
      <Input rotulo="Filtrar por título" value={texto} onChange={(e) => setTexto(e.target.value)} type="search" />
      <FiltrosBusca semAnteriores valores={f} onChange={(m) => atualizar(Object.fromEntries(Object.entries(m).map(([k, v]) => [k, String(v)])))} />
      {erro ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar o acervo" texto={erro} acao={<Button onClick={() => setParams(new URLSearchParams(params))}>Tentar de novo</Button>} />
        : !lista ? <ul className="resultados" role="status" aria-label="Carregando">{[0, 1, 2, 3].map((i) => <li key={i} className="resultado"><div className="sk sk--t" /><div className="sk sk--c" /></li>)}</ul>
        : !lista.length ? <Empty icone={<Library size={28} strokeWidth={1.25} />} titulo="Nenhuma publicação" texto="Retire algum filtro ou mude o título buscado." />
        : (
          <>
            <p className="muted" role="status">{lista.length} {lista.length === 1 ? 'publicação' : 'publicações'}</p>
            <ul className="resultados">
              {lista.map((p) => (
                <li key={p.id} className="resultado">
                  <div className="resultado__topo">
                    <h2 className="resultado__titulo"><Link to={`/acervo/${p.id}`}>{p.titulo}</Link></h2>
                    {p.eh_edicao_atual === false && <Badge variante="anterior" />}
                    {p.paginas != null && <span className="mono resultado__pagina">{p.paginas} p.</span>}
                  </div>
                  <p className="muted resultado__meta">{[p.tipo?.nome, p.fonte?.nome, p.edicao && `${p.edicao}ª edição`, ...(p.categorias ?? []).map((c) => c.nome)].filter(Boolean).join(' · ')}</p>
                  {!!p.eixos?.length && <div className="chips">{p.eixos.map((e) => <SeloEixo key={e.id} eixo={e} />)}</div>}
                </li>
              ))}
            </ul>
          </>
        )}
    </div>
  )
}
