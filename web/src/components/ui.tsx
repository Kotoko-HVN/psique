// Controles base. Estilos em theme.css; aqui só markup acessível.
import { forwardRef, useId, type ButtonHTMLAttributes, type HTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from 'react'
import { Spinner } from './Spinner'

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: 'padrao' | 'primario' | 'sutil' | 'perigo'
  pequeno?: boolean
  icone?: boolean
  bloco?: boolean
  carregando?: boolean
}

export function Button({ variante = 'padrao', pequeno, icone, bloco, carregando, className = '', children, disabled, type = 'button', ...resto }: ButtonProps) {
  const cls = ['btn', variante !== 'padrao' && `btn--${variante}`, pequeno && 'btn--pequeno', icone && 'btn--icone', bloco && 'btn--bloco', className]
    .filter(Boolean)
    .join(' ')
  return (
    <button type={type} className={cls} disabled={disabled || carregando} aria-busy={carregando || undefined} {...resto}>
      {carregando && <Spinner rotulo="Aguarde" />}
      {children}
    </button>
  )
}

type CampoProps = { rotulo: string; ajuda?: ReactNode; erro?: string | null }

/** Rótulo + ajuda + erro ligados por aria ao controle. */
function Campo({ id, rotulo, ajuda, erro, children }: CampoProps & { id: string; children: ReactNode }) {
  return (
    <div className="campo">
      <label className="campo__rotulo" htmlFor={id}>{rotulo}</label>
      {children}
      {erro ? <span className="campo__erro" id={`${id}-erro`}>{erro}</span> : ajuda && <span className="campo__ajuda" id={`${id}-ajuda`}>{ajuda}</span>}
    </div>
  )
}

function descricao(id: string, ajuda: unknown, erro: unknown) {
  return erro ? `${id}-erro` : ajuda ? `${id}-ajuda` : undefined
}

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement> & CampoProps>(function Input(
  { rotulo, ajuda, erro, id, className = '', ...resto }, ref,
) {
  const auto = useId()
  const i = id ?? auto
  return (
    <Campo id={i} rotulo={rotulo} ajuda={ajuda} erro={erro}>
      <input ref={ref} id={i} className={`input ${className}`} aria-invalid={erro ? true : undefined} aria-describedby={descricao(i, ajuda, erro)} {...resto} />
    </Campo>
  )
})

export function Select({ rotulo, ajuda, erro, id, className = '', children, ...resto }: SelectHTMLAttributes<HTMLSelectElement> & CampoProps) {
  const auto = useId()
  const i = id ?? auto
  return (
    <Campo id={i} rotulo={rotulo} ajuda={ajuda} erro={erro}>
      <select id={i} className={`select ${className}`} aria-invalid={erro ? true : undefined} aria-describedby={descricao(i, ajuda, erro)} {...resto}>
        {children}
      </select>
    </Campo>
  )
}

export function Toggle({ ligado, onChange, children, disabled }: { ligado: boolean; onChange: (v: boolean) => void; children: ReactNode; disabled?: boolean }) {
  return (
    <button type="button" role="switch" aria-checked={ligado} className="toggle" onClick={() => onChange(!ligado)} disabled={disabled}>
      <span className="toggle__trilho" aria-hidden="true" />
      {children}
    </button>
  )
}

export function Card({ className = '', ...resto }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`card ${className}`} {...resto} />
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="kbd">{children}</kbd>
}

/** "⌘" no Mac, "Ctrl" nos demais. */
export const teclaMod = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘' : 'Ctrl'
