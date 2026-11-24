import type { ReactNode } from 'react'

/** Estado vazio/erro: diz o que houve e o que fazer (acao). */
export function Empty({ icone, titulo, texto, acao }: { icone?: ReactNode; titulo: string; texto?: ReactNode; acao?: ReactNode }) {
  return (
    <div className="vazio">
      {icone && <div className="vazio__icone" aria-hidden="true">{icone}</div>}
      <h2 className="vazio__titulo">{titulo}</h2>
      {texto && <p className="vazio__texto">{texto}</p>}
      {acao}
    </div>
  )
}
