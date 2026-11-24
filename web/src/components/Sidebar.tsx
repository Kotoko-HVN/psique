import { NavLink, Link } from 'react-router-dom'
import { LogOut, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { useAuth } from '../auth'
import { CONTA, navDoPerfil, type ItemNav } from '../navegacao'

type Props = { aberta: boolean; alternar: () => void; movelAberta: boolean; fecharMovel: () => void }

export function Sidebar({ aberta, alternar, movelAberta, fecharMovel }: Props) {
  const { usuario, sair } = useAuth()
  if (!usuario) return null

  const item = ({ rota, rotulo, icone: Icone }: ItemNav) => (
    <NavLink key={rota} to={rota} className="menulat__item" title={aberta ? undefined : rotulo} onClick={fecharMovel}>
      <Icone size={18} strokeWidth={1.5} aria-hidden="true" />
      <span className="menulat__rotulo">{rotulo}</span>
    </NavLink>
  )

  return (
    <aside className={`menulat${aberta ? ' menulat--aberta' : ''}${movelAberta ? ' menulat--movel' : ''}`} id="menulat" aria-label="Navegação principal">
      <Link to="/busca" className="menulat__marca" aria-label="Psique, ir para a busca">
        <img src="/psique.svg" alt="" />
        <span className="menulat__rotulo">Psique</span>
      </Link>
      <nav className="menulat__nav">{navDoPerfil(usuario.perfil).map(item)}</nav>
      <div className="menulat__rodape">
        {item(CONTA)}
        <button className="menulat__item menulat__alternar" onClick={() => sair()} title={aberta ? undefined : 'Sair'}>
          <LogOut size={18} strokeWidth={1.5} aria-hidden="true" />
          <span className="menulat__rotulo">Sair</span>
        </button>
        <button className="menulat__item menulat__alternar" onClick={alternar} aria-expanded={aberta} aria-controls="menulat" title={aberta ? undefined : 'Expandir menu'}>
          {aberta ? <PanelLeftClose size={18} strokeWidth={1.5} aria-hidden="true" /> : <PanelLeftOpen size={18} strokeWidth={1.5} aria-hidden="true" />}
          <span className="menulat__rotulo">{aberta ? 'Recolher menu' : 'Expandir menu'}</span>
        </button>
      </div>
    </aside>
  )
}
