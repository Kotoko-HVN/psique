import type { ReactNode } from 'react'

const PAGINAS = [28, 29, 30, 31, 32, 33, 34, 35, 36]
const ALVO = 32

/** Moldura de Entrar/Cadastro: marca à esquerda, formulário à direita. */
export function MolduraAcesso({ children }: { children: ReactNode }) {
  return (
    <div className="acesso">
      <section className="acesso__marca">
        <div className="acesso__logo">
          <img src="/psique.svg" alt="" />
          Psique
        </div>
        <div className="acesso__frase">
          <h1>A frase certa, na página exata.</h1>
          <p>Busca no texto completo das 41 Referências Técnicas do CREPOP, com a página pronta para citar.</p>
        </div>
        <div className="regua" aria-hidden="true">
          {PAGINAS.map((p) => (
            <span key={p} className={p === ALVO ? 'regua__alvo' : undefined}>p. {p}</span>
          ))}
        </div>
        <p className="acesso__nota">Documentos públicos do CREPOP, na versão vigente e nas anteriores.</p>
      </section>
      <section className="acesso__form">
        <div className="acesso__caixa">{children}</div>
      </section>
    </div>
  )
}
