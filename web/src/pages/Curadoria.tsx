import { useCallback, useEffect, useState } from 'react'
import { Check, CircleAlert, X } from 'lucide-react'
import { api } from '../api'
import { Badge } from '../components/Badge'
import { Button, Input, Select } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { useToast } from '../components/Toast'
import { EnviarPdf } from '../components/EnviarPdf'

const ABAS = ['Sugestões da IA', 'Eixos', 'Catálogo', 'Leis pendentes', 'Enviar PDF'] as const

/** Carrega uma lista da API com estados de carregando/erro. */
function useLista<T>(caminho: string) {
  const [dados, setDados] = useState<T | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const recarregar = useCallback(() => {
    api<T>(caminho).then((d) => { setDados(d); setErro(null) }).catch((e: Error) => setErro(e.message))
  }, [caminho])
  useEffect(() => { recarregar() }, [recarregar])
  return { dados, erro, recarregar }
}

function Estado({ erro, recarregar }: { erro: string | null; recarregar: () => void }) {
  return erro
    ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar" texto={erro} acao={<Button onClick={recarregar}>Tentar de novo</Button>} />
    : <div className="carregando-tela"><Spinner grande /></div>
}

export function Curadoria() {
  const [aba, setAba] = useState<(typeof ABAS)[number]>(ABAS[0])
  return (
    <div className="pagina">
      <h1>Curadoria</h1>
      <div role="tablist" className="abas" aria-label="Seções da curadoria">
        {ABAS.map((a) => <button key={a} role="tab" id={`aba-${a}`} aria-selected={a === aba} aria-controls="painel-aba" className="abas__aba" onClick={() => setAba(a)}>{a}</button>)}
      </div>
      <div role="tabpanel" id="painel-aba" aria-labelledby={`aba-${aba}`}>
        {aba === ABAS[0] ? <Sugestoes /> : aba === ABAS[1] ? <Eixos /> : aba === ABAS[2] ? <Catalogo /> : aba === ABAS[3] ? <Leis /> : <EnviarPdf />}
      </div>
    </div>
  )
}

type Sugestao = { id: number; publicacao_id: number; titulo: string; eixo: { id: number; nome: string }; origem: string; situacao: string; criado_em: string }

function Sugestoes() {
  const toast = useToast()
  const { dados, erro, recarregar } = useLista<Sugestao[]>('/curadoria/sugestoes')
  const [marcadas, setMarcadas] = useState<Set<number>>(new Set())
  const [foco, setFoco] = useState<number[]>([])

  async function decidir(acao: 'confirmar' | 'rejeitar', alvo?: number[]) {
    const ids = alvo ?? (marcadas.size ? [...marcadas] : foco)
    if (!ids.length) return
    const r = await Promise.allSettled(ids.map((id) => api(`/classificacoes/${id}/${acao}`, { method: 'POST' })))
    const falhas = r.filter((x) => x.status === 'rejected').length
    const n = ids.length - falhas
    const verbo = acao === 'confirmar' ? 'aceita' : 'rejeitada'
    toast(falhas ? `${falhas} de ${ids.length} falharam.` : n === 1 ? `1 sugestão ${verbo}.` : `${n} sugestões ${verbo}s.`, falhas ? 'erro' : 'ok')
    setMarcadas(new Set()); recarregar()
  }

  // a = aceitar, r = rejeitar (marcadas, ou a publicação em foco)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test((e.target as HTMLElement).tagName) && (e.target as HTMLInputElement).type !== 'checkbox') return
      if (e.key === 'a') decidir('confirmar')
      else if (e.key === 'r') decidir('rejeitar')
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  if (!dados) return <Estado erro={erro} recarregar={recarregar} />
  if (!dados.length) return <Empty titulo="Nenhuma sugestão pendente" texto="Quando a IA sugerir eixos para publicações novas, elas aparecem aqui para revisão." />
  // uma linha por publicação, com um chip por eixo sugerido
  const grupos = [...dados.reduce((m, s) => m.set(s.publicacao_id, [...(m.get(s.publicacao_id) ?? []), s]), new Map<number, Sugestao[]>()).values()]
  const todas = dados.map((d) => d.id)
  const alternar = (ids: number[]) => setMarcadas((s) => { const n = new Set(s); const todos = ids.every((i) => n.has(i)); ids.forEach((i) => (todos ? n.delete(i) : n.add(i))); return n })
  const alvo = marcadas.size || foco.length
  return (
    <>
      <div className="barra-acoes">
        <Button variante="sutil" pequeno onClick={() => setMarcadas(marcadas.size === todas.length ? new Set() : new Set(todas))}>{marcadas.size === todas.length ? 'Desmarcar todas' : 'Marcar todas'}</Button>
        <Button variante="primario" pequeno disabled={!alvo} onClick={() => decidir('confirmar')}>Aceitar{alvo ? ` (${alvo})` : ''} <kbd className="kbd">a</kbd></Button>
        <Button pequeno disabled={!alvo} onClick={() => decidir('rejeitar')}>Rejeitar{alvo ? ` (${alvo})` : ''} <kbd className="kbd">r</kbd></Button>
        <span className="muted">{marcadas.size} {marcadas.size === 1 ? 'marcada' : 'marcadas'}</span>
      </div>
      <ul className="resultados">
        {grupos.map((g) => {
          const ids = g.map((s) => s.id)
          return (
            <li key={g[0].publicacao_id} className="resultado resultado--linha" tabIndex={0} onFocus={() => setFoco(ids)} aria-current={foco[0] === ids[0] ? 'true' : undefined}>
              <input type="checkbox" checked={ids.every((i) => marcadas.has(i))} onChange={() => alternar(ids)} aria-label={`Selecionar ${g[0].titulo}`} />
              <span className="resultado__titulo">{g[0].titulo}</span>
              <span className="chips">
                {g.map((s) => (
                  <span key={s.id} className="chip-eixo">
                    <Badge variante="ia">{s.eixo.nome}</Badge>
                    <Button variante="sutil" pequeno icone aria-label={`Aceitar eixo ${s.eixo.nome}`} onClick={() => decidir('confirmar', [s.id])}><Check size={14} strokeWidth={1.5} /></Button>
                    <Button variante="sutil" pequeno icone aria-label={`Rejeitar eixo ${s.eixo.nome}`} onClick={() => decidir('rejeitar', [s.id])}><X size={14} strokeWidth={1.5} /></Button>
                  </span>
                ))}
              </span>
            </li>
          )
        })}
      </ul>
    </>
  )
}

type Eixo = { id: number; nome: string }

function Eixos() {
  const toast = useToast()
  const { dados, erro, recarregar } = useLista<Eixo[]>('/eixos')
  const [novo, setNovo] = useState('')
  const [edit, setEdit] = useState<Eixo | null>(null)
  async function salvar(e: React.FormEvent) {
    e.preventDefault()
    try {
      if (edit) await api(`/eixos/${edit.id}`, { method: 'PATCH', body: { nome: edit.nome.trim() } })
      else await api('/eixos', { method: 'POST', body: { nome: novo.trim() } })
      setEdit(null); setNovo(''); recarregar()
    } catch (err) { toast((err as Error).message, 'erro') }
  }
  if (!dados) return <Estado erro={erro} recarregar={recarregar} />
  return (
    <>
      <form onSubmit={salvar} className="listas__nova">
        <Input rotulo={edit ? 'Renomear eixo' : 'Novo eixo'} value={edit ? edit.nome : novo} onChange={(e) => (edit ? setEdit({ ...edit, nome: e.target.value }) : setNovo(e.target.value))} />
        <Button variante="primario" type="submit">{edit ? 'Salvar' : 'Criar'}</Button>
        {edit && <Button variante="sutil" onClick={() => setEdit(null)}>Cancelar</Button>}
      </form>
      <ul className="ficha__lista eixos">
        {dados.map((e) => <li key={e.id}>{e.nome} <Button variante="sutil" pequeno onClick={() => setEdit(e)}>Editar</Button></li>)}
      </ul>
    </>
  )
}

type Pub = { id: number; titulo: string; edicao: number | null; data_site: string | null; data_obra: string | null; url_oficial: string | null; data_conferencia_fonte: string | null; obra: { id: number; nome: string } | null }
type ObraOpt = { id: number; nome: string; publicacoes: { id: number; titulo: string; edicao: number | null }[] }
const CAMPOS = ['titulo', 'edicao', 'data_obra', 'data_site', 'data_conferencia_fonte', 'url_oficial', 'obra_id'] as const
type Form = Record<(typeof CAMPOS)[number], string>
const paraForm = (p: Pub): Form => ({
  titulo: p.titulo, edicao: String(p.edicao ?? ''), data_obra: p.data_obra ?? '', data_site: p.data_site ?? '',
  data_conferencia_fonte: p.data_conferencia_fonte ?? '', url_oficial: p.url_oficial ?? '', obra_id: String(p.obra?.id ?? ''),
})

function Catalogo() {
  const toast = useToast()
  const { dados, erro, recarregar } = useLista<Pub[]>('/publicacoes')
  const { dados: obras } = useLista<ObraOpt[]>('/obras')
  const [sel, setSel] = useState<Pub | null>(null)
  const [form, setForm] = useState<Form | null>(null)
  async function salvar(e: React.FormEvent) {
    e.preventDefault()
    if (!sel || !form) return
    // só o que mudou: campo não carregado ou intocado nunca vira null no PATCH
    const orig = paraForm(sel)
    const corpo: Record<string, unknown> = {}
    for (const k of CAMPOS) {
      const v = form[k].trim()
      if (v === orig[k].trim()) continue
      if (k === 'edicao' || k === 'obra_id') { if (v) corpo[k] = Number(v) }
      else corpo[k] = v || null
    }
    if (!Object.keys(corpo).length) { toast('Nada a salvar.', 'ok'); return }
    try { await api(`/publicacoes/${sel.id}`, { method: 'PATCH', body: corpo }); toast('Publicação atualizada.', 'ok'); setSel(null); setForm(null); recarregar() } catch (err) { toast((err as Error).message, 'erro') }
  }
  const set = (k: keyof Form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => form && setForm({ ...form, [k]: e.target.value })
  if (!dados) return <Estado erro={erro} recarregar={recarregar} />
  return (
    <div className="listas">
      <ul className="listas__itens">
        {dados.map((p) => <li key={p.id}><button className="listas__item" aria-current={sel?.id === p.id ? 'true' : undefined} onClick={() => { setSel(p); setForm(paraForm(p)) }}>{p.titulo}</button></li>)}
      </ul>
      {sel && form ? (
        <form onSubmit={salvar} className="form-grade">
          <Input rotulo="Título" value={form.titulo} onChange={set('titulo')} required />
          <Input rotulo="Edição" type="number" min={1} value={form.edicao} onChange={set('edicao')} />
          <Input rotulo="Data da obra (texto livre)" value={form.data_obra} onChange={set('data_obra')} />
          <Input rotulo="Data no site" type="date" value={form.data_site} onChange={set('data_site')} />
          <Input rotulo="Conferido em" type="date" value={form.data_conferencia_fonte} onChange={set('data_conferencia_fonte')} />
          <Input rotulo="URL oficial" type="url" value={form.url_oficial} onChange={set('url_oficial')} />
          <Select rotulo="Obra" value={form.obra_id} onChange={set('obra_id')} ajuda="Liga esta publicação às demais edições da mesma obra.">
            <option value="">{sel.obra ? 'Sem alteração' : 'Sem obra'}</option>
            {(obras ?? []).map((o) => <option key={o.id} value={o.id}>{o.nome} ({o.publicacoes.map((x) => `ed. ${x.edicao}`).join(', ')})</option>)}
          </Select>
          <div><Button variante="primario" type="submit">Salvar</Button></div>
        </form>
      ) : <Empty titulo="Escolha uma publicação" texto="Selecione na lista para editar os dados do catálogo." />}
    </div>
  )
}

type Lei = { numero: number | string; ano: number | null; total_paginas: number; total_publicacoes: number; situacao: string | null }
/** "Lei nº 8.080/1990" (ou "Lei nº 8.080" sem ano). */
const rotuloLei = (l: Lei) => `Lei nº ${Number(l.numero).toLocaleString('pt-BR')}${l.ano ? `/${l.ano}` : ''}`
const SITUACOES = ['não conferida', 'em vigor', 'revogada', 'alterada']

function Leis() {
  const toast = useToast()
  const { dados, erro, recarregar } = useLista<Lei[]>('/curadoria/leis-pendentes')
  async function mudar(l: Lei, situacao: string) {
    try {
      await api(`/leis/${l.numero}`, { method: 'PATCH', body: { situacao, data_conferencia: new Date().toISOString().slice(0, 10) } })
      toast('Situação atualizada.', 'ok'); recarregar()
    } catch (err) { toast((err as Error).message, 'erro') }
  }
  if (!dados) return <Estado erro={erro} recarregar={recarregar} />
  if (!dados.length) return <Empty titulo="Nenhuma lei pendente" texto="Todas as leis citadas já têm texto trazido ou situação conferida." />
  return (
    <div className="tabela-rolagem">
      <table className="tabela">
        <thead><tr><th scope="col">Lei</th><th scope="col">Páginas</th><th scope="col">Publicações</th><th scope="col">Situação</th></tr></thead>
        <tbody>
          {dados.map((l) => (
            <tr key={`${l.numero}-${l.ano}`}>
              <th scope="row">{rotuloLei(l)}</th>
              <td className="mono">{l.total_paginas}</td>
              <td className="mono">{l.total_publicacoes}</td>
              <td><Select rotulo="Situação" className="sel-compacto" value={l.situacao ?? ''} onChange={(e) => mudar(l, e.target.value)}>
                                {SITUACOES.map((s) => <option key={s} value={s}>{s}</option>)}
              </Select></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
