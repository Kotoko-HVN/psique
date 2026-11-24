import { useCallback, useEffect, useState } from 'react'
import { CircleAlert, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import { Badge } from '../components/Badge'
import { Button } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { useToast } from '../components/Toast'

type Consultas = { total: number; itens: { id: number; usuario_id: number | null; usuario_email: string | null; termo: string; criado_em: string; prazo_guarda: string; anonimizado: boolean }[] }
type Acesso = { usuario_email: string; recurso: string; criado_em: string }
/** "registro_consulta?pagina=2" -> "Consultas registradas (página 2)". */
const recurso = (r: string) => {
  const m = /^registro_consulta(?:\?pagina=(\d+))?$/.exec(r)
  return m ? `Consultas registradas${m[1] ? ` (página ${m[1]})` : ''}` : r
}
const quando = (iso: string) => new Date(iso).toLocaleString('pt-BR')

export function Privacidade() {
  const toast = useToast()
  const [pagina, setPagina] = useState(1)
  const [c, setC] = useState<Consultas | null>(null)
  const [acessos, setAcessos] = useState<Acesso[] | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)
  // tamanho de página inferido da 1ª resposta (o contrato não o informa)
  const [porPagina, setPorPagina] = useState(0)

  const carregar = useCallback(() => {
    setC(null); setErro(null)
    api<Consultas>(`/privacidade/consultas?pagina=${pagina}`)
      .then((r) => { setC(r); setPorPagina((p) => Math.max(p, r.itens.length)) })
      .catch((e: Error) => setErro(e.message))
    // cada leitura de consultas gera um registro de acesso; recarrega o log depois
    api<Acesso[]>('/privacidade/acessos').then(setAcessos).catch(() => setAcessos([]))
  }, [pagina])
  useEffect(() => { carregar() }, [carregar])

  async function anonimizar() {
    if (!confirm('Anonimizar agora todas as consultas com prazo de guarda vencido? Isto não pode ser desfeito.')) return
    setOcupado(true)
    try { const r = await api<{ anonimizados: number }>('/privacidade/anonimizar-vencidos', { method: 'POST' }); toast(`${r.anonimizados} registros anonimizados.`, 'ok'); carregar() } catch (e) { toast((e as Error).message, 'erro') } finally { setOcupado(false) }
  }
  const paginas = c && porPagina ? Math.ceil(c.total / porPagina) : 1

  return (
    <div className="pagina">
      <h1>Privacidade</h1>
      <div className="aviso" role="note"><ShieldAlert size={16} strokeWidth={1.5} aria-hidden="true" />
        <span><strong>Dados pessoais.</strong> Cada vez que você abre esta lista, o acesso é registrado no log abaixo.</span></div>
      <div className="barra-acoes"><Button onClick={anonimizar} carregando={ocupado}>Anonimizar vencidos</Button></div>

      <section aria-label="Consultas">
        <h2>Consultas registradas</h2>
        {erro ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar" texto={erro} acao={<Button onClick={carregar}>Tentar de novo</Button>} />
          : !c ? <div className="carregando-tela"><Spinner grande /></div>
          : !c.itens.length ? <Empty titulo="Sem consultas" texto="Nenhuma consulta registrada nesta página." />
          : (
            <>
              <p className="muted" role="status">{c.total.toLocaleString('pt-BR')} consultas</p>
              <div className="tabela-rolagem"><table className="tabela">
                <thead><tr><th scope="col">Quando</th><th scope="col">Usuário</th><th scope="col">Termo</th><th scope="col">Guardar até</th><th scope="col">Situação</th></tr></thead>
                <tbody>{c.itens.map((i) => (
                  <tr key={i.id}>
                    <td className="mono">{quando(i.criado_em)}</td><td>{i.usuario_email ?? '—'}</td><td>{i.termo || '—'}</td>
                    <td className="mono">{quando(i.prazo_guarda)}</td>
                    <td>{i.anonimizado ? <Badge variante="neutro">Anonimizado</Badge> : <Badge variante="destaque">Identificado</Badge>}</td>
                  </tr>))}</tbody>
              </table></div>
              {paginas > 1 && (
                <nav className="paginacao" aria-label="Páginas">
                  <Button pequeno disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>Anterior</Button>
                  <span className="mono muted">{pagina} / {paginas}</span>
                  <Button pequeno disabled={pagina >= paginas} onClick={() => setPagina(pagina + 1)}>Próxima</Button>
                </nav>)}
            </>
          )}
      </section>

      <section aria-label="Log de acessos">
        <h2>Quem acessou dados pessoais</h2>
        {!acessos ? <Spinner rotulo="Carregando log" /> : !acessos.length ? <p className="muted">Nenhum acesso registrado.</p> : (
          <div className="tabela-rolagem"><table className="tabela">
            <thead><tr><th scope="col">Quando</th><th scope="col">Usuário</th><th scope="col">Recurso</th></tr></thead>
            <tbody>{acessos.map((a, i) => <tr key={i}><td className="mono">{quando(a.criado_em)}</td><td>{a.usuario_email}</td><td>{recurso(a.recurso)}</td></tr>)}</tbody>
          </table></div>
        )}
      </section>
    </div>
  )
}
