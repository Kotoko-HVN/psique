import { useEffect, useState } from 'react'
import { api } from '../api'
import { Select, Toggle } from './ui'

type Op = { valor: string; rotulo: string }
type Listas = { eixos: Op[]; tipos: Op[]; fontes: Op[]; categorias: Op[] }
export type Filtros = { eixo: string; categoria: string; tipo: string; fonte: string; anteriores: boolean }

type Item = { id: number; nome: string }
const ops = (xs: (Item | null | undefined)[]): Op[] =>
  [...new Map(xs.filter((x): x is Item => !!x).map((x) => [x.id, { valor: String(x.id), rotulo: x.nome }])).values()]
    .sort((a, b) => a.rotulo.localeCompare(b.rotulo, 'pt-BR'))

export function FiltrosBusca({ valores, onChange, semAnteriores, aberto }: { aberto?: boolean; valores: Filtros; onChange: (f: Partial<Filtros>) => void; semAnteriores?: boolean }) {
  const [l, setL] = useState<Listas>({ eixos: [], tipos: [], fontes: [], categorias: [] })
  useEffect(() => {
    // falha aqui só esvazia os filtros; a busca continua funcionando
    Promise.all([api<Item[]>('/eixos'), api<{ tipo?: Item; fonte?: Item; categorias?: Item[] }[]>('/publicacoes')])
      .then(([eixos, pubs]) => setL({
        eixos: ops(eixos),
        tipos: ops(pubs.map((p) => p.tipo)),
        fontes: ops(pubs.map((p) => p.fonte)),
        categorias: ops(pubs.flatMap((p) => p.categorias ?? [])),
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
    <div id="filtros-busca" className={`filtros${aberto ? ' filtros--abertos' : ''}`}>
      {sel('Eixo', 'eixo', l.eixos)}
      {sel('Categoria', 'categoria', l.categorias)}
      {sel('Tipo', 'tipo', l.tipos)}
      {sel('Fonte', 'fonte', l.fontes)}
      {!semAnteriores && <Toggle ligado={valores.anteriores} onChange={(v) => onChange({ anteriores: v })}>Incluir edições e versões anteriores</Toggle>}
    </div>
  )
}
