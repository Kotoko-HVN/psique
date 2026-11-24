import { useEffect, useState } from 'react'
import { api } from '../api'
import { Select, Toggle } from './ui'

type Op = { valor: string; rotulo: string }
type Listas = { eixos: Op[]; tipos: Op[]; fontes: Op[]; categorias: Op[] }
export type Filtros = { eixo: string; categoria: string; tipo: string; fonte: string; anteriores: boolean }

// shortcut: tipo/fonte/categoria vêm de /publicacoes (sem endpoint próprio); aceita string ou {id,nome}. Trocar se surgir endpoint dedicado.
const op = (v: unknown): Op | null => {
  if (v == null || v === '') return null
  if (typeof v === 'object') {
    const o = v as { id?: unknown; nome?: unknown }
    return o.id == null ? null : { valor: String(o.id), rotulo: String(o.nome ?? o.id) }
  }
  return { valor: String(v), rotulo: String(v) }
}
const unicos = (xs: (Op | null)[]) =>
  [...new Map(xs.filter((x): x is Op => !!x).map((x) => [x.valor, x])).values()].sort((a, b) => a.rotulo.localeCompare(b.rotulo, 'pt-BR'))

export function FiltrosBusca({ valores, onChange }: { valores: Filtros; onChange: (f: Partial<Filtros>) => void }) {
  const [l, setL] = useState<Listas>({ eixos: [], tipos: [], fontes: [], categorias: [] })
  useEffect(() => {
    // falha aqui só esvazia os filtros; a busca continua funcionando
    Promise.all([api<{ id: number; nome: string }[]>('/eixos'), api<Record<string, unknown>[]>('/publicacoes')])
      .then(([eixos, pubs]) => setL({
        eixos: eixos.map((e) => ({ valor: String(e.id), rotulo: e.nome })),
        tipos: unicos(pubs.map((p) => op(p.tipo))),
        fontes: unicos(pubs.map((p) => op(p.fonte))),
        categorias: unicos(pubs.flatMap((p) => (Array.isArray(p.categorias) ? p.categorias : [p.categorias]).map(op))),
      }))
      .catch(() => {})
  }, [])
  const sel = (rotulo: string, chave: 'eixo' | 'categoria' | 'tipo' | 'fonte', ops: Op[]) => (
    <Select rotulo={rotulo} value={valores[chave]} onChange={(e) => onChange({ [chave]: e.target.value })}>
      <option value="">Todos</option>
      {ops.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
    </Select>
  )
  return (
    <div className="filtros">
      {sel('Eixo', 'eixo', l.eixos)}
      {sel('Categoria', 'categoria', l.categorias)}
      {sel('Tipo', 'tipo', l.tipos)}
      {sel('Fonte', 'fonte', l.fontes)}
      <Toggle ligado={valores.anteriores} onChange={(v) => onChange({ anteriores: v })}>Incluir edições e versões anteriores</Toggle>
    </div>
  )
}
