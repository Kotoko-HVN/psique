import { NavLink, Link } from 'react-router-dom'
import { LogOut, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { useAuth } from '../auth'
import { CONTA, navDoPerfil, type ItemNav } from '../navegacao'

type Props = { aberta: boolean; alternar: () => void; movelAberta: boolean; fecharMovel: () => void }

export function Sidebar({ aberta, alternar, movelAberta, fecharMovel }: Props) {
  const { usuario, sair } = useAuth()
  if (!usuario) return null

  const item = ({ rota, rotulo, icone: Icone }: ItemNav) => (
    <NavLink key={rota} to={rota} className="sidebar__item" title={aberta ? undefined : rotulo} onClick={fecharMovel}>
      <Icone size={18} strokeWidth={1.5} aria-hidden="true" />
      <span className="sidebar__rotulo">{rotulo}</span>
    </NavLink>
  )

  return (
    <aside className={`sidebar${aberta ? ' sidebar--aberta' : ''}${movelAberta ? ' sidebar--movel' : ''}`} id="sidebar" aria-label="Navegação principal">
      <Link to="/busca" className="sidebar__marca" aria-label="Psique, ir para a busca">
        <img src="/psique.svg" alt="" />
        <span className="sidebar__rotulo">Psique</span>
      </Link>
      <nav className="sidebar__nav">{navDoPerfil(usuario.perfil).map(item)}</nav>
      <div className="sidebar__rodape">
        {item(CONTA)}
        <button className="sidebar__item sidebar__alternar" onClick={() => sair()} title={aberta ? undefined : 'Sair'}>
          <LogOut size={18} strokeWidth={1.5} aria-hidden="true" />
          <span className="sidebar__rotulo">Sair</span>
        </button>
        <button className="sidebar__item sidebar__alternar" onClick={alternar} aria-expanded={aberta} aria-controls="sidebar" title={aberta ? undefined : 'Expandir menu'}>
          {aberta ? <PanelLeftClose size={18} strokeWidth={1.5} aria-hidden="true" /> : <PanelLeftOpen size={18} strokeWidth={1.5} aria-hidden="true" />}
          <span className="sidebar__rotulo">{aberta ? 'Recolher menu' : 'Expandir menu'}</span>
        </button>
      </div>
    </aside>
  )
}
