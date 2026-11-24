import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowDown, ArrowUp, CornerDownLeft, FileText, Search, TextSearch } from 'lucide-react'
import { api } from '../api'
import { useAuth } from '../auth'
import { CONTA, navDoPerfil } from '../navegacao'
import { Spinner } from './Spinner'
import { Kbd } from './ui'

// shortcut: formato de /api/sugestoes assumido como [{id, titulo}]; ajustar se a Task 5 devolver outro.
type Sugestao = { id: number; titulo: string }

type Opcao = { id: string; grupo: 'Busca' | 'Publicações' | 'Ir para'; rotulo: string; dica?: string; icone: ReactNode; ir: () => void }

const normalizar = (s: string) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()

export function CommandPalette({ fechar }: { fechar: () => void }) {
  const { usuario } = useAuth()
  const navigate = useNavigate()
  const uid = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [q, setQ] = useState('')
  const [ativo, setAtivo] = useState(0)
  const [sugestoes, setSugestoes] = useState<Sugestao[]>([])
  const [buscando, setBuscando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  // Foco no campo ao abrir; devolve o foco a quem abriu ao fechar.
  useEffect(() => {
    const anterior = document.activeElement as HTMLElement | null
    inputRef.current?.focus()
    return () => anterior?.focus()
  }, [])

  const termo = q.trim()
  useEffect(() => {
    if (termo.length < 2) {
      setSugestoes([])
      setErro(null)
      setBuscando(false)
      return
    }
    const ctrl = new AbortController()
    setBuscando(true)
    const t = setTimeout(() => {
      api<Sugestao[]>(`/sugestoes?q=${encodeURIComponent(termo)}`, { signal: ctrl.signal })
        .then((r) => { setSugestoes(r); setErro(null) })
        .catch((e) => { if (e.name !== 'AbortError') setErro(e.message) })
        .finally(() => { if (!ctrl.signal.aborted) setBuscando(false) })
    }, 150)
    return () => { clearTimeout(t); ctrl.abort() }
  }, [termo])

  const opcoes = useMemo<Opcao[]>(() => {
    if (!usuario) return []
    const ir = (rota: string) => () => { navigate(rota); fechar() }
    const n = normalizar(termo)
    const lista: Opcao[] = []
    if (termo) {
      lista.push({
        id: 'buscar', grupo: 'Busca', rotulo: `Buscar “${termo}” no texto das publicações`,
        icone: <TextSearch size={16} strokeWidth={1.5} />, ir: ir(`/busca?q=${encodeURIComponent(termo)}`),
      })
    }
    for (const s of sugestoes) {
      lista.push({ id: `pub-${s.id}`, grupo: 'Publicações', rotulo: s.titulo, icone: <FileText size={16} strokeWidth={1.5} />, ir: ir(`/acervo/${s.id}`) })
    }
    for (const item of [...navDoPerfil(usuario.perfil), CONTA]) {
      if (n && !normalizar(`${item.rotulo} ${item.descricao}`).includes(n)) continue
      const Icone = item.icone
      lista.push({ id: `nav-${item.rota}`, grupo: 'Ir para', rotulo: item.rotulo, dica: item.descricao, icone: <Icone size={16} strokeWidth={1.5} />, ir: ir(item.rota) })
    }
    return lista
  }, [usuario, termo, sugestoes, navigate, fechar])

  useEffect(() => setAtivo(0), [opcoes])

  const idOpcao = (i: number) => `${uid}-op-${i}`
  useEffect(() => {
    document.getElementById(idOpcao(ativo))?.scrollIntoView({ block: 'nearest' })
  }, [ativo])

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    const total = opcoes.length
    if (e.key === 'ArrowDown' && total) { e.preventDefault(); setAtivo((a) => (a + 1) % total) }
    else if (e.key === 'ArrowUp' && total) { e.preventDefault(); setAtivo((a) => (a - 1 + total) % total) }
    else if (e.key === 'Home' && total) { e.preventDefault(); setAtivo(0) }
    else if (e.key === 'End' && total) { e.preventDefault(); setAtivo(total - 1) }
    else if (e.key === 'Enter') { e.preventDefault(); opcoes[ativo]?.ir() }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); fechar() }
    else if (e.key === 'Tab') e.preventDefault() // foco preso no diálogo: só um controle
  }

  const grupos = (['Busca', 'Publicações', 'Ir para'] as const).filter((g) => opcoes.some((o) => o.grupo === g))
  const listaId = `${uid}-lista`

  return (
    <div className="paleta-fundo" onMouseDown={(e) => e.target === e.currentTarget && fechar()}>
      <div className="paleta" role="dialog" aria-modal="true" aria-label="Ir para publicação ou página">
        <div className="paleta__campo">
          {buscando ? <Spinner rotulo="Buscando títulos" /> : <Search size={18} strokeWidth={1.5} aria-hidden="true" />}
          <input
            ref={inputRef}
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Título da publicação, ou uma página do Psique"
            role="combobox"
            aria-expanded={opcoes.length > 0}
            aria-controls={listaId}
            aria-activedescendant={opcoes.length ? idOpcao(ativo) : undefined}
            aria-autocomplete="list"
            autoComplete="off"
            spellCheck={false}
          />
          <Kbd>Esc</Kbd>
        </div>

        <div className="paleta__lista" id={listaId} role="listbox" aria-label="Resultados">
          {grupos.map((g) => (
            <div key={g} role="group" aria-labelledby={`${uid}-g-${g}`}>
              <div className="paleta__grupo" id={`${uid}-g-${g}`}>{g}</div>
              {opcoes.map((o, i) => o.grupo === g && (
                <div
                  key={o.id}
                  id={idOpcao(i)}
                  role="option"
                  aria-selected={i === ativo}
                  className="paleta__item"
                  onMouseMove={() => i !== ativo && setAtivo(i)}
                  onClick={o.ir}
                >
                  <span aria-hidden="true">{o.icone}</span>
                  <span className="paleta__item-texto">{o.rotulo}</span>
                  {o.dica && <span className="paleta__item-dica">{o.dica}</span>}
                </div>
              ))}
            </div>
          ))}
          {erro && <div className="paleta__estado" role="alert">{erro}</div>}
          {!buscando && !erro && termo.length >= 2 && sugestoes.length === 0 && (
            <div className="paleta__estado">Nenhum título com “{termo}”. Use Enter para buscar no texto.</div>
          )}
        </div>

        <div className="paleta__rodape" aria-hidden="true">
          <span><Kbd><ArrowUp size={11} /></Kbd><Kbd><ArrowDown size={11} /></Kbd> navegar</span>
          <span><Kbd><CornerDownLeft size={11} /></Kbd> abrir</span>
          <span><Kbd>Esc</Kbd> fechar</span>
        </div>
      </div>
    </div>
  )
}
