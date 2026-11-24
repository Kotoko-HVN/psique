import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react'
import { CircleExclamationPoint, Check, Info, X } from 'lucide-react'

type Tipo = 'info' | 'ok' | 'erro'
type Item = { id: number; tipo: Tipo; texto: string }
type Avisar = (texto: string, tipo?: Tipo) => void

const Ctx = createContext<Avisar>(() => {})

const ICONES = { info: Info, ok: Check, erro: CircleExclamationPoint }

export function ToastProvider({ children }: { children: ReactNode }) {
  const [itens, setItens] = useState<Item[]>([])
  const seq = useRef(0)

  const fechar = useCallback((id: number) => setItens((xs) => xs.filter((x) => x.id !== id)), [])
  const avisar = useCallback<Avisar>((texto, tipo = 'info') => {
    const id = ++seq.current
    setItens((xs) => [...xs.slice(-2), { id, tipo, texto }])
    setTimeout(() => fechar(id), tipo === 'erro' ? 7000 : 4000)
  }, [fechar])

  return (
    <Ctx.Provider value={avisar}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {itens.map(({ id, tipo, texto }) => {
          const Icone = ICONES[tipo]
          return (
            <div key={id} className={`toast toast--${tipo}`} role={tipo === 'erro' ? 'alert' : undefined}>
              <Icone className="toast__icone" size={16} strokeWidth={1.75} aria-hidden="true" />
              <span className="toast__texto">{texto}</span>
              <button className="btn btn--sutil btn--pequeno btn--icone toast__fechar" onClick={() => fechar(id)} aria-label="Fechar aviso">
                <X size={14} />
              </button>
            </div>
          )
        })}
      </div>
    </Ctx.Provider>
  )
}

/** const avisar = useToast(); avisar('Lista criada', 'ok') */
export const useToast = () => useContext(Ctx)
