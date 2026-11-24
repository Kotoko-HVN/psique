import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bookmark, CircleAlert, Pencil, Trash2 } from 'lucide-react'
import { api } from '../api'
import { Badge } from '../components/Badge'
import { BotaoCitar } from '../components/BotaoCitar'
import { Button, Input, Select } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { useToast } from '../components/Toast'

type Lista = { id: number; nome: string }
type Trecho = {
  id: number; pagina_id: number; versao_id: number; publicacao_id: number; titulo: string
  pagina_pdf: number; pagina_impressa: number | null; texto: string; etiqueta: { id: number; nome: string }
}
type Detalhe = Lista & { trechos: Trecho[] }

/** Texto recolhido em ~3 linhas; "Ver mais" expande. */
function TrechoTexto({ texto }: { texto: string }) {
  const [aberto, setAberto] = useState(false)
  return (
    <>
      <blockquote className={`resultado__trecho${aberto ? '' : ' trecho--recolhido'}`}>{texto}</blockquote>
      {texto.length > 240 && <Button variante="sutil" pequeno onClick={() => setAberto(!aberto)} aria-expanded={aberto}>{aberto ? 'Ver menos' : 'Ver mais'}</Button>}
    </>
  )
}

export function Listas() {
  const toast = useToast()
  const [listas, setListas] = useState<Lista[] | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [sel, setSel] = useState<number | null>(null)
  const [det, setDet] = useState<Detalhe | null>(null)
  const [nome, setNome] = useState('')
  const [erroNome, setErroNome] = useState<string | null>(null)
  const [editando, setEditando] = useState<string | null>(null)
  const [filtro, setFiltro] = useState('')

  const carregar = useCallback(() => api<Lista[]>('/listas').then((l) => { setListas(l); setErro(null); setSel((s) => s ?? l[0]?.id ?? null) }).catch((e: Error) => setErro(e.message)), [])
  useEffect(() => { carregar() }, [carregar])
  const abrir = useCallback((id: number) => api<Detalhe>(`/listas/${id}`).then(setDet).catch((e: Error) => toast(e.message, 'erro')), [toast])
  useEffect(() => { setDet(null); setFiltro(''); if (sel != null) abrir(sel) }, [sel, abrir])

  // 422 do nome (LGPD) vem em pt-BR do backend e é mostrado no campo
  async function criar(e: React.FormEvent) {
    e.preventDefault()
    setErroNome(null)
    try {
      const nova = await api<Lista>('/listas', { method: 'POST', body: { nome: nome.trim() } })
      setNome(''); setSel(nova.id); carregar()
    } catch (err) { setErroNome((err as Error).message) }
  }
  async function renomear(e: React.FormEvent) {
    e.preventDefault()
    if (!det || editando == null) return
    try {
      await api(`/listas/${det.id}`, { method: 'PATCH', body: { nome: editando.trim() } })
      setEditando(null); carregar(); abrir(det.id)
    } catch (err) { setErroNome((err as Error).message) }
  }
  async function excluir() {
    if (!det || !confirm(`Apagar a lista “${det.nome}” e seus trechos?`)) return
    try { await api(`/listas/${det.id}`, { method: 'DELETE' }); setSel(null); setDet(null); carregar() } catch (err) { toast((err as Error).message, 'erro') }
  }
  async function removerTrecho(id: number) {
    try { await api(`/trechos/${id}`, { method: 'DELETE' }); if (det) abrir(det.id) } catch (err) { toast((err as Error).message, 'erro') }
  }

  return (
    <div className="pagina">
      <h1>Minhas listas</h1>
      <div className="aviso" role="note">
        <CircleAlert size={16} strokeWidth={1.5} aria-hidden="true" />
        <span><strong>Aqui só entram trechos das Referências.</strong> Não há campo de anotação e o nome da lista não pode conter dados de pessoas atendidas (LGPD).</span>
      </div>
      {erro ? <Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível carregar as listas" texto={erro} acao={<Button onClick={carregar}>Tentar de novo</Button>} />
        : !listas ? <div className="carregando-tela"><Spinner grande /></div>
        : (
          <div className="listas">
            <aside>
              <form onSubmit={criar} className="listas__nova">
                <Input rotulo="Nova lista" value={nome} onChange={(e) => setNome(e.target.value)} maxLength={60} erro={editando == null ? erroNome : null} placeholder="Ex.: Atuação no CRAS (não use nomes de pessoas)" />
                <Button variante="primario" type="submit" disabled={!nome.trim()}>Criar</Button>
              </form>
              <ul className="listas__itens">
                {listas.map((l) => (
                  <li key={l.id}><button className="listas__item" aria-current={l.id === sel ? 'true' : undefined} onClick={() => { setSel(l.id); setErroNome(null); setEditando(null) }}>{l.nome}</button></li>
                ))}
              </ul>
            </aside>
            <section aria-live="polite">
              {!listas.length ? <Empty icone={<Bookmark size={28} strokeWidth={1.25} />} titulo="Você ainda não tem listas" texto="Crie uma lista e, na busca ou no leitor, use Salvar para guardar trechos para citar depois." />
                : !det ? <div className="carregando-tela"><Spinner grande /></div>
                : (
                  <>
                    <div className="listas__cab">
                      {editando == null ? (
                        <>
                          <h2>{det.nome}</h2>
                          <Button variante="sutil" pequeno icone aria-label="Renomear lista" onClick={() => { setEditando(det.nome); setErroNome(null) }}><Pencil size={14} strokeWidth={1.5} /></Button>
                          <Button variante="perigo" pequeno icone aria-label="Apagar lista" onClick={excluir}><Trash2 size={14} strokeWidth={1.5} /></Button>
                        </>
                      ) : (
                        <form onSubmit={renomear} className="listas__nova">
                          <Input rotulo="Novo nome" value={editando} onChange={(e) => setEditando(e.target.value)} maxLength={60} erro={erroNome} autoFocus onKeyDown={(e) => e.key === 'Escape' && setEditando(null)} />
                          <Button variante="primario" type="submit">Salvar</Button>
                          <Button variante="sutil" onClick={() => setEditando(null)}>Cancelar</Button>
                        </form>
                      )}
                    </div>
                    {det.trechos.length > 0 && (() => {
                      const etqs = [...new Map(det.trechos.map((t) => [t.etiqueta.id, t.etiqueta.nome])).entries()]
                      return etqs.length > 1 && <Select rotulo="Filtrar por etiqueta" value={filtro} onChange={(e) => setFiltro(e.target.value)}>
                        <option value="">Todas</option>{etqs.map(([id, n]) => <option key={id} value={id}>{n}</option>)}</Select>
                    })()}
                    {!det.trechos.length ? <Empty titulo="Lista vazia" texto="Salve trechos pela busca ou pelo leitor." acao={<Link className="btn" to="/busca">Ir para a busca</Link>} /> : (
                      <ul className="resultados">
                        {det.trechos.filter((t) => !filtro || String(t.etiqueta.id) === filtro).map((t) => (
                          <li key={t.id} className="resultado">
                            <div className="resultado__topo">
                              <h3 className="resultado__titulo"><Link to={`/acervo/${t.publicacao_id}`}>{t.titulo}</Link></h3>
                              <Badge variante="destaque">{t.etiqueta.nome}</Badge>
                              <span className="mono resultado__pagina">p. {t.pagina_pdf}{t.pagina_impressa != null && t.pagina_impressa !== t.pagina_pdf ? ` (impressa ${t.pagina_impressa})` : ''}</span>
                            </div>
                            <TrechoTexto texto={t.texto} />
                            <div className="resultado__acoes">
                              <Link className="btn btn--pequeno" to={`/ler/${t.versao_id}/${t.pagina_pdf}?pub=${t.publicacao_id}`}>Abrir no leitor</Link>
                              <BotaoCitar publicacaoId={t.publicacao_id} paginaPdf={t.pagina_pdf} pequeno />
                              <Button variante="perigo" pequeno onClick={() => removerTrecho(t.id)}>Remover</Button>
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </>
                )}
            </section>
          </div>
        )}
    </div>
  )
}
