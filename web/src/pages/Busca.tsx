import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { CircleAlert, ListFilter, Search, SearchX } from 'lucide-react'
import { api } from '../api'
import { Button, Kbd } from '../components/ui'
import { Empty } from '../components/Empty'
import { FiltrosBusca, type Filtros } from '../components/FiltrosBusca'
import { ResultadoItem, type ItemBusca } from '../components/ResultadoItem'

type Resposta = {
  total: number; tempo_ms: number; aviso?: string; itens: ItemBusca[]
  por_publicacao: { publicacao_id: number; titulo: string; ocorrencias: number }[]
}
const POR_PAGINA = 20

export function Busca() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''
  const pagina = Number(params.get('pagina')) || 1
  const filtros: Filtros = {
    eixo: params.get('eixo') ?? '', categoria: params.get('categoria') ?? '',
    tipo: params.get('tipo') ?? '', fonte: params.get('fonte') ?? '', anteriores: params.get('anteriores') === 'true',
  }
  const [texto, setTexto] = useState(q)
  const [dados, setDados] = useState<Resposta | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [filtrosAbertos, setFiltrosAbertos] = useState(false)
  const nFiltros = (['eixo', 'categoria', 'tipo', 'fonte'] as const).filter((k) => filtros[k]).length + (filtros.anteriores ? 1 : 0)
  const campo = useRef<HTMLInputElement>(null)
  // registro de consulta (LGPD): só busca submetida (Enter ou URL com ?q=), não o debounce nem paginação/filtro
  const viaDebounce = useRef<string | null>(null)
  const registrada = useRef<string | null>(null)
  const forcar = useRef(false)
  const [tick, setTick] = useState(0)

  function atualizar(mudancas: Record<string, string | null>) {
    const p = new URLSearchParams(params)
    for (const [k, v] of Object.entries(mudancas)) v ? p.set(k, v) : p.delete(k)
    if (!('pagina' in mudancas)) p.delete('pagina')
    setParams(p, { replace: true })
  }

  // URL -> campo (ex.: vindo do ⌘K ou de link compartilhado)
  useEffect(() => setTexto(q), [q])

  // campo -> URL, com debounce
  useEffect(() => {
    if (texto.trim() === q.trim()) return
    const t = setTimeout(() => { viaDebounce.current = texto.trim(); atualizar({ q: texto.trim() || null }) }, 250)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [texto])

  // "/" foca a busca
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const alvo = e.target as HTMLElement
      if (e.key === '/' && !e.metaKey && !e.ctrlKey && !/INPUT|TEXTAREA|SELECT/.test(alvo.tagName) && !alvo.isContentEditable) {
        e.preventDefault()
        campo.current?.focus()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => {
    if (!q.trim()) { setDados(null); setErro(null); return }
    const ctl = new AbortController()
    const qs = new URLSearchParams({ q })
    if (pagina > 1) qs.set('pagina', String(pagina))
    for (const k of ['eixo', 'categoria', 'tipo', 'fonte'] as const) if (filtros[k]) qs.set(k, filtros[k])
    if (filtros.anteriores) qs.set('anteriores', 'true')
    if (forcar.current || (q !== registrada.current && q !== viaDebounce.current)) { qs.set('registrar', '1'); registrada.current = q; forcar.current = false }
    setCarregando(true)
    api<Resposta>(`/busca?${qs}`, { signal: ctl.signal })
      .then((r) => { setDados(r); setErro(null); setCarregando(false) })
      .catch((e: Error) => { if (e.name !== 'AbortError') { setErro(e.message); setCarregando(false) } })
    return () => ctl.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.toString(), tick])

  const paginas = dados ? Math.ceil(dados.total / POR_PAGINA) : 0

  return (
    <div className="busca">
      <form className="busca__campo" role="search" onSubmit={(e) => { e.preventDefault(); forcar.current = true; viaDebounce.current = null; atualizar({ q: texto.trim() || null }); setTick((n) => n + 1) }}>
        <Search size={20} strokeWidth={1.5} aria-hidden="true" />
        <input ref={campo} className="busca__input" type="search" value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={300}
          placeholder="Busque uma frase, termo ou lei…" aria-label="Buscar nas Referências Técnicas" autoFocus aria-keyshortcuts="/" />
        <Kbd>/</Kbd>
      </form>

      <Button className="busca__filtros-botao" pequeno onClick={() => setFiltrosAbertos(!filtrosAbertos)} aria-expanded={filtrosAbertos} aria-controls="filtros-busca">
        <ListFilter size={14} strokeWidth={1.5} aria-hidden="true" /> Filtros{nFiltros ? ` (${nFiltros})` : ''}
      </Button>
      <FiltrosBusca aberto={filtrosAbertos} valores={filtros} onChange={(f) => atualizar(Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v === false ? null : String(v)])))} />

      {!q.trim() ? (
        <Empty icone={<Search size={28} strokeWidth={1.25} />} titulo="Busque nas Referências Técnicas" texto="Digite uma frase ou termo. Cada resultado mostra a página exata e abre o PDF já com o trecho destacado." />
      ) : erro ? (
        <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível buscar" texto={erro} acao={<Button onClick={() => atualizar({ q })}>Tentar de novo</Button>} />
      ) : !dados ? (
        <Esqueleto />
      ) : (
        <div className="busca__corpo" aria-busy={carregando}>
          <section aria-label="Resultados">
            <p className="busca__contagem" role="status">
              {dados.total === 0 ? 'Nenhum resultado' : `${dados.total.toLocaleString('pt-BR')} ${dados.total === 1 ? 'resultado' : 'resultados'}`}{' '}
              <span className="mono muted">em {dados.tempo_ms} ms</span>
            </p>
            {dados.aviso && <div className="aviso"><CircleAlert size={16} strokeWidth={1.5} aria-hidden="true" /><span>{dados.aviso}</span></div>}
            {dados.itens.length === 0 ? (
              <Empty icone={<SearchX size={28} strokeWidth={1.25} />} titulo="Nada encontrado" texto={filtros.anteriores ? 'Tente outras palavras ou retire os filtros.' : 'Tente outras palavras, retire filtros ou inclua edições e versões anteriores.'} />
            ) : (
              <ul className={`resultados${carregando ? ' resultados--carregando' : ''}`}>
                {dados.itens.map((i) => <ResultadoItem key={`${i.pagina_id}`} item={i} q={q} />)}
              </ul>
            )}
            {paginas > 1 && (
              <nav className="paginacao" aria-label="Páginas de resultados">
                <Button pequeno disabled={pagina <= 1} onClick={() => atualizar({ pagina: String(pagina - 1) })}>Anterior</Button>
                <span className="mono muted">{pagina} / {paginas}</span>
                <Button pequeno disabled={pagina >= paginas} onClick={() => atualizar({ pagina: String(pagina + 1) })}>Próxima</Button>
              </nav>
            )}
          </section>
          {dados.por_publicacao.length > 0 && (
            <details className="busca__lateral" open={!window.matchMedia('(max-width: 640px)').matches}>
              <summary className="busca__lateral-titulo">Por publicação ({dados.por_publicacao.length})</summary>
              <ul>
                {dados.por_publicacao.map((p) => (
                  <li key={p.publicacao_id}><Link to={`/acervo/${p.publicacao_id}`}>{p.titulo}</Link><span className="mono muted">{p.ocorrencias}</span></li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </div>
  )
}

function Esqueleto() {
  return (
    <div className="busca__corpo" role="status" aria-label="Buscando">
      <ul className="resultados">
        {[0, 1, 2, 3].map((i) => <li key={i} className="resultado"><div className="sk sk--t" /><div className="sk" /><div className="sk sk--c" /></li>)}
      </ul>
    </div>
  )
}
