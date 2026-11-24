import { useCallback, useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { Menu, Search } from 'lucide-react'
import { useAuth } from '../auth'
import { Sidebar } from './Sidebar'
import { CommandPalette } from './CommandPalette'
import { Kbd, teclaMod } from './ui'

const CHAVE_SIDEBAR = 'psique.sidebar'

const NOME_PERFIL: Record<string, string> = {
  estudante: 'Estudante', profissional: 'Profissional', curador: 'Curadoria',
  gestor: 'Gestão', encarregado: 'Encarregado LGPD', admin: 'Administração',
}

export function Layout() {
  const { usuario } = useAuth()
  const loc = useLocation()
  const [aberta, setAberta] = useState(() => localStorage.getItem(CHAVE_SIDEBAR) !== '0')
  const [movel, setMovel] = useState(false)
  const [paleta, setPaleta] = useState(false)

  const alternar = useCallback(() => {
    setAberta((v) => {
      localStorage.setItem(CHAVE_SIDEBAR, v ? '0' : '1')
      return !v
    })
  }, [])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaleta((v) => !v)
      }
      if (e.key === 'Escape') setMovel(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => setMovel(false), [loc.pathname])

  return (
    <div className="app">
      <Sidebar aberta={aberta} alternar={alternar} movelAberta={movel} fecharMovel={() => setMovel(false)} />
      <div className="principal">
        <header className="topo">
          <button className="btn btn--sutil btn--icone topo__menu" onClick={() => setMovel(true)} aria-label="Abrir menu" aria-controls="sidebar" aria-expanded={movel}>
            <Menu size={18} strokeWidth={1.5} />
          </button>
          <button className="topo__busca" onClick={() => setPaleta(true)} aria-haspopup="dialog" aria-keyshortcuts="Control+K Meta+K">
            <Search size={16} strokeWidth={1.5} aria-hidden="true" />
            <span>Ir para publicação ou página…</span>
            <Kbd>{teclaMod} K</Kbd>
          </button>
          {usuario && (
            <div className="topo__usuario">
              <span>{usuario.nome.split(' ')[0]}</span>
              <span className="badge">{NOME_PERFIL[usuario.perfil] ?? usuario.perfil}</span>
            </div>
          )}
        </header>
        <main className="conteudo" id="conteudo">
          <Outlet />
        </main>
      </div>
      {movel && <div className="sidebar-fundo" onClick={() => setMovel(false)} aria-hidden="true" />}
      {paleta && <CommandPalette fechar={() => setPaleta(false)} />}
    </div>
  )
}
