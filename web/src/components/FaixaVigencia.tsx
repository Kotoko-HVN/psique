import { Link } from 'react-router-dom'
import { TriangleAlert } from 'lucide-react'

/** Aviso fixo quando o que se lê não é a versão vigente nem a edição atual (RF-N05). */
export function FaixaVigencia({ tipo, ano, destino }: { tipo: 'versao' | 'edicao'; ano?: string | null; destino: string | null }) {
  const sufixo = ano ? ` (${ano})` : ''
  return (
    <div className="aviso" role="status">
      <TriangleAlert size={16} strokeWidth={1.5} aria-hidden="true" />
      <span>
        <strong>{tipo === 'edicao' ? `Edição anterior${sufixo}` : `Versão anterior${sufixo}`}.</strong>{' '}
        Esta não é a {tipo === 'edicao' ? 'edição atual' : 'versão vigente'}.{' '}
        {destino ? <Link to={destino}>{tipo === 'edicao' ? 'Ver edição atual' : 'Ver versão vigente'}</Link> : 'Confira a edição atual no acervo.'}
      </span>
    </div>
  )
}
