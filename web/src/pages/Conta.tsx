import { useEffect, useState } from 'react'
import { CircleAlert } from 'lucide-react'
import { api } from '../api'
import { useAuth } from '../auth'
import { Button } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { useToast } from '../components/Toast'

// shortcut: formato de /conta/historico assumido como [{termo, criado_em}]; ajustar se o backend variar.
type Consulta = { termo: string; criado_em: string }

export function Conta() {
  const { usuario } = useAuth()
  const toast = useToast()
  const [hist, setHist] = useState<Consulta[] | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const carregar = () => api<Consulta[]>('/conta/historico').then((h) => { setHist(h); setErro(null) }).catch((e: Error) => setErro(e.message))
  useEffect(() => { carregar() }, [])

  async function apagar() {
    if (!confirm('Apagar todo o seu histórico de buscas? Isto não pode ser desfeito.')) return
    try { await api('/conta/historico', { method: 'DELETE' }); setHist([]); toast('Histórico apagado.', 'ok') } catch (e) { toast((e as Error).message, 'erro') }
  }

  return (
    <div className="pagina">
      <h1>Conta</h1>
      <section className="card ficha__bloco">
        <h2>Seus dados</h2>
        <dl className="ficha__dl">
          <dt>Nome</dt><dd>{usuario?.nome}</dd>
          <dt>E-mail</dt><dd>{usuario?.email}</dd>
          <dt>Perfil</dt><dd>{usuario?.perfil}</dd>
          {usuario?.municipio && <><dt>Município</dt><dd>{usuario.municipio}</dd></>}
        </dl>
      </section>

      <section className="ficha__bloco">
        <div className="listas__cab">
          <h2>Meu histórico de buscas</h2>
          <Button variante="perigo" pequeno onClick={apagar} disabled={!hist?.length}>Apagar tudo</Button>
        </div>
        {erro ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar o histórico" texto={erro} acao={<Button onClick={carregar}>Tentar de novo</Button>} />
          : !hist ? <Spinner rotulo="Carregando histórico" />
          : !hist.length ? <p className="muted">Nenhuma busca guardada.</p>
          : <ul className="ficha__lista">{hist.map((h, i) => <li key={i}>{h.termo} <span className="mono muted">{new Date(h.criado_em).toLocaleString('pt-BR')}</span></li>)}</ul>}
      </section>

      <section className="card ficha__bloco" aria-labelledby="politica">
        <h2 id="politica">Como usamos suas buscas</h2>
        <ul className="ficha__lista">
          <li><strong>Finalidade:</strong> entender o uso do portal e melhorar o acervo e a busca.</li>
          <li><strong>Prazo:</strong> as buscas ficam guardadas por 90 dias; depois são anonimizadas.</li>
          <li><strong>Quem vê:</strong> você vê as suas. A gestão vê só estatísticas agregadas, sem nomes. O encarregado de dados pode consultar os registros, e cada consulta dele fica registrada.</li>
          <li><strong>Seus direitos:</strong> você pode apagar todo o seu histórico a qualquer momento, aqui.</li>
        </ul>
      </section>
    </div>
  )
}
