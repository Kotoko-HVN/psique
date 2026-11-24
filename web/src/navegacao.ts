import { BadgeCheck, Bookmark, ChartColumn, CircleUser, Library, Search, ShieldCheck, UsersRound, type LucideIcon } from 'lucide-react'
import type { Perfil } from './auth'

export type ItemNav = { rota: string; rotulo: string; icone: LucideIcon; perfis?: Perfil[]; descricao: string }

// Fonte única para Sidebar, ⌘K e guardas de rota (App.tsx).
export const NAV: ItemNav[] = [
  { rota: '/busca', rotulo: 'Busca', icone: Search, descricao: 'Busca no texto das 41 Referências' },
  { rota: '/acervo', rotulo: 'Acervo', icone: Library, descricao: 'Todas as publicações e versões' },
  { rota: '/listas', rotulo: 'Minhas listas', icone: Bookmark, perfis: ['estudante', 'profissional', 'curador', 'admin'], descricao: 'Trechos que você guardou' },
  { rota: '/curadoria', rotulo: 'Curadoria', icone: BadgeCheck, perfis: ['curador', 'admin'], descricao: 'Revisar eixos, leis e catálogo' },
  { rota: '/painel', rotulo: 'Painel de uso', icone: ChartColumn, perfis: ['gestor', 'encarregado', 'admin'], descricao: 'Estatísticas agregadas de uso' },
  { rota: '/privacidade', rotulo: 'Privacidade', icone: ShieldCheck, perfis: ['encarregado'], descricao: 'Consultas, anonimização e acessos' },
  { rota: '/admin', rotulo: 'Admin', icone: UsersRound, perfis: ['admin'], descricao: 'Usuários e perfis' },
]

export const CONTA: ItemNav = { rota: '/conta', rotulo: 'Conta', icone: CircleUser, descricao: 'Seus dados e histórico de buscas' }

export const navDoPerfil = (perfil: Perfil) => NAV.filter((i) => !i.perfis || i.perfis.includes(perfil))

export const perfisDa = (rota: string) => NAV.find((i) => i.rota === rota)?.perfis

/** Destino pós-login: cai em /busca se a rota pedida não é do perfil (ex.: ?volta=/curadoria de outra conta). */
export function destinoDoPerfil(destino: string, perfil: Perfil): string {
  const item = NAV.find((i) => destino === i.rota || destino.startsWith(i.rota + '/') || destino.startsWith(i.rota + '?'))
  return item?.perfis && !item.perfis.includes(perfil) ? '/busca' : destino
}
