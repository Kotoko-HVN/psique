import { useCallback, useEffect, useState } from 'react'
import { CircleAlert } from 'lucide-react'
import { api } from '../api'
import { useAuth, type Perfil } from '../auth'
import { Badge } from '../components/Badge'
import { Button } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { useToast } from '../components/Toast'

type Linha = { id: number; nome: string; email: string; perfil: Perfil; municipio: string | null; ativo: boolean; criado_em: string }
const PERFIS: Perfil[] = ['estudante', 'profissional', 'curador', 'gestor', 'encarregado', 'admin']

export function Admin() {
  const { usuario } = useAuth()
  const toast = useToast()
  const [lista, setLista] = useState<Linha[] | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const carregar = useCallback(() => { api<Linha[]>('/admin/usuarios').then((l) => { setLista(l); setErro(null) }).catch((e: Error) => setErro(e.message)) }, [])
  useEffect(() => { carregar() }, [carregar])

  async function alterar(u: Linha, mudanca: { perfil?: Perfil; ativo?: boolean }) {
    try { await api(`/admin/usuarios/${u.id}`, { method: 'PATCH', body: mudanca }); toast('Usuário atualizado.', 'ok') } catch (e) { toast((e as Error).message, 'erro') }
    carregar()
  }

  return (
    <div className="pagina">
      <h1>Admin</h1>
      {erro ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar os usuários" texto={erro} acao={<Button onClick={carregar}>Tentar de novo</Button>} />
        : !lista ? <div className="carregando-tela"><Spinner grande /></div>
        : (
          <>
            <p className="muted" role="status">{lista.length} usuários</p>
            <div className="tabela-rolagem"><table className="tabela">
              <thead><tr><th scope="col">Nome</th><th scope="col">E-mail</th><th scope="col">Município</th><th scope="col">Perfil</th><th scope="col">Situação</th></tr></thead>
              <tbody>{lista.map((u) => {
                const eu = u.id === usuario?.id
                return (
                  <tr key={u.id}>
                    <th scope="row">{u.nome}</th><td>{u.email}</td><td>{u.municipio ?? '—'}</td>
                    <td><select className="select sel-compacto" aria-label={`Perfil de ${u.nome}`} value={u.perfil} disabled={eu} onChange={(e) => alterar(u, { perfil: e.target.value as Perfil })}>
                      {PERFIS.map((p) => <option key={p} value={p}>{p}</option>)}</select></td>
                    <td>{u.ativo ? <Badge variante="vigente">Ativo</Badge> : <Badge variante="anterior">Desativado</Badge>}{' '}
                      <Button pequeno variante={u.ativo ? 'perigo' : 'padrao'} disabled={eu} title={eu ? 'Você não pode desativar a própria conta' : undefined}
                        onClick={() => (u.ativo ? confirm(`Desativar ${u.nome}? A sessão dela será encerrada.`) : true) && alterar(u, { ativo: !u.ativo })}>{u.ativo ? 'Desativar' : 'Ativar'}</Button></td>
                  </tr>)
              })}</tbody>
            </table></div>
          </>
        )}
    </div>
  )
}
