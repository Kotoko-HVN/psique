import { Link } from 'react-router-dom'
import { BookOpen } from 'lucide-react'
import { Badge } from './Badge'
import { BotaoCitar } from './BotaoCitar'
import { SalvarTrecho } from './SalvarTrecho'

export type ItemBusca = {
  pagina_id: number; publicacao_id: number; titulo: string; versao_id: number; versao_numero: number
  vigente: boolean; edicao_atual: boolean; pagina_pdf: number; pagina_impressa: number | null; trecho_html: string; rank: number
}

export function ResultadoItem({ item, q }: { item: ItemBusca; q: string }) {
  const impressa = item.pagina_impressa != null && item.pagina_impressa !== item.pagina_pdf ? ` (impressa ${item.pagina_impressa})` : ''
  const href = `/ler/${item.versao_id}/${item.pagina_pdf}?q=${encodeURIComponent(q)}&pub=${item.publicacao_id}`
  return (
    <li className="resultado">
      <div className="resultado__topo">
        <h3 className="resultado__titulo"><Link to={`/acervo/${item.publicacao_id}`}>{item.titulo}</Link></h3>
        {item.vigente && item.edicao_atual ? <Badge variante="vigente" /> : <Badge variante="anterior" />}
        <span className="mono resultado__pagina">p. {item.pagina_pdf}{impressa}</span>
      </div>
      {/* trecho_html: o backend escapa tudo e só deixa <mark> */}
      <p className="resultado__trecho" dangerouslySetInnerHTML={{ __html: item.trecho_html }} />
      <div className="resultado__acoes">
        <Link className="btn btn--pequeno" to={href}><BookOpen size={14} strokeWidth={1.5} aria-hidden="true" /> Abrir</Link>
        <BotaoCitar publicacaoId={item.publicacao_id} paginaPdf={item.pagina_pdf} pequeno />
        <SalvarTrecho versaoId={item.versao_id} paginaPdf={item.pagina_pdf} paginaId={item.pagina_id} pequeno />
      </div>
    </li>
  )
}
