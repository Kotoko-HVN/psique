import { Link } from 'react-router-dom'
import { TriangleAlert } from 'lucide-react'

/** Aviso fixo quando a versão aberta não é a vigente (RF-N05). */
export function FaixaVigencia({ vigente, versaoAtualId, pagina, q }: { vigente: boolean; versaoAtualId: number | null; pagina: number; q?: string }) {
  if (vigente) return null
  const qs = q ? `?q=${encodeURIComponent(q)}` : ''
  return (
    <div className="aviso" role="status">
      <TriangleAlert size={16} strokeWidth={1.5} aria-hidden="true" />
      <span>
        <strong>Versão não vigente.</strong>{' '}
        {versaoAtualId ? <Link to={`/ler/${versaoAtualId}/${pagina}${qs}`}>Ver edição atual</Link> : 'Confira a edição atual no acervo.'}
      </span>
    </div>
  )
}
