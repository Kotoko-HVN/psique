import { useEffect, useState } from 'react'
import { CircleAlert, Info } from 'lucide-react'
import { api } from '../api'
import { Button, Select } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'

type Uso = {
  buscas_por_dia: { dia: string; total: number }[]; termos_top: { termo: string; total: number }[]
  por_perfil: { perfil: string; total: number }[]; por_municipio: { municipio: string; total: number }[]
}

const soma = (xs: { total: number }[]) => xs.reduce((a, x) => a + x.total, 0)
const dm = (iso: string) => { const [, m, d] = iso.slice(0, 10).split('-'); return `${d}/${m}` }
const dmy = (iso: string) => new Date(iso).toLocaleDateString('pt-BR', { timeZone: 'UTC' })
const NOME_PERFIL: Record<string, string> = { estudante: 'Estudante', profissional: 'Profissional', curador: 'Curadoria', gestor: 'Gestão', encarregado: 'Encarregado LGPD', admin: 'Administração', desconhecido: 'Não identificado' }
const fmt = (n: number) => n.toLocaleString('pt-BR')

/** Barras horizontais em CSS; o valor aparece escrito em cada linha. */
function Barras({ titulo, itens }: { titulo: string; itens: { rotulo: string; total: number }[] }) {
  const max = Math.max(1, ...itens.map((i) => i.total))
  return (
    <section className="card painel__grafico" aria-label={titulo}>
      <h2>{titulo}</h2>
      {!itens.length ? <p className="muted">Sem dados no período.</p> : (
        <ul className="barras">
          {itens.map((i) => (
            <li key={i.rotulo}>
              <span className="barras__rotulo">{i.rotulo}</span>
              <span className="barras__trilho" aria-hidden="true"><span className="barras__valor" style={{ width: `${(i.total / max) * 100}%` }} /></span>
              <span className="mono barras__numero">{fmt(i.total)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Colunas em SVG; a tabela dentro de <details> é a alternativa textual. */
function PorDia({ dias }: { dias: Uso['buscas_por_dia'] }) {
  const max = Math.max(1, ...dias.map((d) => d.total))
  const L = 600, A = 120, w = L / Math.max(dias.length, 1)
  // poucas barras: largura limitada (1 dia não vira bloco sólido) e valor escrito acima de cada uma
  const bw = Math.min(Math.max(w - 2, 1), 48)
  return (
    <section className="card painel__grafico" aria-label="Buscas por dia">
      <h2>Buscas por dia</h2>
      {!dias.length ? <p className="muted">Sem dados no período.</p> : (
        <>
          <svg viewBox={`0 0 ${L} ${A + 32}`} className="colunas" role="img" aria-label={`Buscas por dia: de ${fmt(Math.min(...dias.map((d) => d.total)))} a ${fmt(max)} por dia, em ${dias.length} ${dias.length === 1 ? 'dia' : 'dias'}`}>
            {dias.map((d, i) => {
              const h = (d.total / max) * A
              const x = i * w + (w - bw) / 2
              return (
                <g key={d.dia}>
                  <rect x={x} y={16 + A - h} width={bw} height={h} rx="2" className="colunas__barra"><title>{`${dmy(d.dia)}: ${d.total}`}</title></rect>
                  {dias.length <= 15 && <text x={x + bw / 2} y={12 + A - h} textAnchor="middle" className="colunas__eixo">{d.total}</text>}
                  {dias.length <= 10 && <text x={x + bw / 2} y={A + 30} textAnchor="middle" className="colunas__eixo">{dm(d.dia)}</text>}
                </g>
              )
            })}
            {dias.length > 10 && <>
              <text x="0" y={A + 30} className="colunas__eixo">{dm(dias[0].dia)}</text>
              <text x={L} y={A + 30} textAnchor="end" className="colunas__eixo">{dm(dias[dias.length - 1].dia)}</text>
            </>}
          </svg>
          <details><summary>Ver valores por dia</summary>
            <table className="tabela"><thead><tr><th scope="col">Dia</th><th scope="col">Buscas</th></tr></thead>
              <tbody>{dias.map((d) => <tr key={d.dia}><th scope="row" className="mono">{dmy(d.dia)}</th><td className="mono">{d.total}</td></tr>)}</tbody></table>
          </details>
        </>
      )}
    </section>
  )
}

export function Painel() {
  const [dias, setDias] = useState('30')
  const [uso, setUso] = useState<Uso | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  useEffect(() => {
    const ctl = new AbortController()
    setUso(null); setErro(null)
    api<Uso>(`/painel/uso?dias=${dias}`, { signal: ctl.signal }).then(setUso).catch((e: Error) => e.name !== 'AbortError' && setErro(e.message))
    return () => ctl.abort()
  }, [dias])

  return (
    <div className="pagina">
      <h1>Painel de uso</h1>
      <div className="aviso" role="note"><Info size={16} strokeWidth={1.5} aria-hidden="true" />
        <span><strong>Dados agregados.</strong> Municípios e perfis com menos de 5 usuários aparecem juntos em “Outros”; termos só aparecem se buscados por 3 ou mais pessoas.</span></div>
      <div className="filtros"><Select rotulo="Período" value={dias} onChange={(e) => setDias(e.target.value)}>
        {['7', '30', '90'].map((d) => <option key={d} value={d}>Últimos {d} dias</option>)}</Select></div>
      {erro ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar o painel" texto={erro} acao={<Button onClick={() => setDias(dias)}>Tentar de novo</Button>} />
        : !uso ? <div className="carregando-tela"><Spinner grande /></div>
        : (
          <>
            <div className="kpis">
              <div className="card kpi"><span className="kpi__valor mono">{fmt(soma(uso.buscas_por_dia))}</span><span className="muted">buscas no período</span></div>
              <div className="card kpi"><span className="kpi__valor mono">{fmt(Math.round(soma(uso.buscas_por_dia) / Math.max(uso.buscas_por_dia.length, 1)))}</span><span className="muted">buscas por dia, em média</span></div>
              <div className="card kpi"><span className="kpi__valor mono">{uso.termos_top.length}</span><span className="muted">{uso.termos_top.length === 1 ? 'termo frequente' : 'termos frequentes'}</span></div>
            </div>
            <PorDia dias={uso.buscas_por_dia} />
            <div className="painel__grade">
              <Barras titulo="Termos mais buscados" itens={uso.termos_top.map((t) => ({ rotulo: t.termo, total: t.total }))} />
              <Barras titulo="Por perfil" itens={uso.por_perfil.map((t) => ({ rotulo: NOME_PERFIL[t.perfil] ?? t.perfil, total: t.total }))} />
              <Barras titulo="Por município" itens={uso.por_municipio.map((t) => ({ rotulo: t.municipio, total: t.total }))} />
            </div>
          </>
        )}
    </div>
  )
}
