import type { ReactNode } from 'react'

export type VarianteBadge = 'vigente' | 'anterior' | 'ia' | 'curador' | 'destaque' | 'neutro'

const PADRAO: Partial<Record<VarianteBadge, string>> = {
  vigente: 'Vigente',
  anterior: 'Versão anterior',
  ia: 'Sugestão da IA',
  curador: 'Curadoria',
}

/** ia = sugestão não revisada (borda tracejada); curador = confirmada (sólida). */
export function Badge({ variante = 'neutro', children, title }: { variante?: VarianteBadge; children?: ReactNode; title?: string }) {
  return (
    <span className={`badge badge--${variante}`} title={title}>
      {children ?? PADRAO[variante]}
    </span>
  )
}
