import { useState } from 'react'
import { BookmarkCheck, BookmarkPlus } from 'lucide-react'
import { api } from '../api'
import { Button, Input, Select } from './ui'
import { useToast } from './Toast'

type Lista = { id: number; nome: string }
type Etiqueta = { id: number; nome: string }
// pagina_id e texto: o backend deve incluí-los em GET /versoes/{id}/paginas/{n} (ver relatório)
type Pagina = { pagina_id?: number; texto?: string }

/** Posição da seleção no texto da página, tolerando diferença de espaços/quebras. */
export function localizar(texto: string, selecao: string): [number, number] | null {
  const palavras = selecao.split(/\s+/).filter(Boolean)
  if (!palavras.length) return null
  const re = new RegExp(palavras.map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('\\s+'), 'i')
  const m = re.exec(texto)
  return m ? [m.index, Math.min(m.index + m[0].length, m.index + 2000)] : null
}

/** Salva a seleção (ou a página inteira, se não achar) numa lista, com etiqueta. */
export function SalvarTrecho({ versaoId, paginaPdf, selecao, pequeno, paginaId }: {
  versaoId: number; paginaPdf: number; selecao?: string; pequeno?: boolean; paginaId?: number
}) {
  const toast = useToast()
  const [aberto, setAberto] = useState(false)
  const [dados, setDados] = useState<{ listas: Lista[]; etiquetas: Etiqueta[]; pagina: Pagina } | null>(null)
  const [lista, setLista] = useState('')
  const [etiqueta, setEtiqueta] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const [salvoEm, setSalvoEm] = useState<string | null>(null)
  const [nomeNova, setNomeNova] = useState('')
  const [erroNova, setErroNova] = useState<string | null>(null)

  async function abrir() {
    setAberto(true)
    try {
      const [listas, etiquetas, pagina] = await Promise.all([
        api<Lista[]>('/listas'), api<Etiqueta[]>('/etiquetas'), api<Pagina>(`/versoes/${versaoId}/paginas/${paginaPdf}`),
      ])
      setDados({ listas, etiquetas, pagina })
      setLista(String(listas[0]?.id ?? ''))
      setEtiqueta(String(etiquetas[0]?.id ?? ''))
    } catch (e) {
      toast((e as Error).message, 'erro')
      setAberto(false)
    }
  }

  // sem listas: cria no próprio popover e já salva nela
  async function criarESalvar() {
    setErroNova(null)
    try {
      const nova = await api<Lista>('/listas', { method: 'POST', body: { nome: nomeNova.trim() } })
      await salvar(nova)
    } catch (e) { setErroNova((e as Error).message) }
  }

  async function salvar(nova?: Lista) {
    if (!dados) return
    const id = paginaId ?? dados.pagina.pagina_id
    const texto = dados.pagina.texto ?? ''
    if (!id || !texto) return toast('A página ainda não está disponível para salvar.', 'erro')
    const pos = selecao ? localizar(texto, selecao) : null
    const [inicio, fim] = pos ?? [0, Math.min(texto.length, 2000)]
    setOcupado(true)
    try {
      await api(`/listas/${nova?.id ?? lista}/trechos`, { method: 'POST', body: { pagina_id: id, inicio, fim, etiqueta_id: Number(etiqueta) } })
      toast(pos || !selecao ? 'Trecho salvo.' : 'Página salva (a seleção não foi localizada no texto).', 'ok')
      setSalvoEm(nova?.nome ?? dados.listas.find((l) => String(l.id) === lista)?.nome ?? '')
      setAberto(false)
    } catch (e) {
      if (nova) throw e
      toast((e as Error).message, 'erro')
    } finally {
      setOcupado(false)
    }
  }

  return (
    <span className="salvar">
      <Button variante="sutil" pequeno={pequeno} onClick={abrir} aria-expanded={aberto} title={selecao ? 'Salvar a seleção' : 'Salvar a página'}>
        {salvoEm != null ? <BookmarkCheck size={14} strokeWidth={1.5} aria-hidden="true" /> : <BookmarkPlus size={14} strokeWidth={1.5} aria-hidden="true" />} {salvoEm != null ? 'Salvo' : 'Salvar'}
      </Button>
      {salvoEm && <span className="sr-only" role="status">Salvo em {salvoEm}</span>}
      {aberto && (
        <div className="salvar__painel card" role="dialog" aria-label="Salvar trecho" onKeyDown={(e) => e.key === 'Escape' && setAberto(false)}>
          {!dados ? <p className="muted">Carregando…</p> : !dados.listas.length ? (
            <form onSubmit={(e) => { e.preventDefault(); criarESalvar() }} className="listas__nova">
              <Input rotulo="Nome da nova lista" value={nomeNova} onChange={(e) => setNomeNova(e.target.value)} maxLength={60} erro={erroNova} autoFocus placeholder="Ex.: Atuação no CRAS (sem nomes de pessoas)" />
              <Button variante="primario" type="submit" disabled={!nomeNova.trim()} carregando={ocupado}>Criar e salvar</Button>
            </form>
          ) : (
            <>
              <Select rotulo="Lista" value={lista} onChange={(e) => setLista(e.target.value)} autoFocus>
                {dados.listas.map((l) => <option key={l.id} value={l.id}>{l.nome}</option>)}
              </Select>
              <Select rotulo="Etiqueta" value={etiqueta} onChange={(e) => setEtiqueta(e.target.value)}>
                {dados.etiquetas.map((t) => <option key={t.id} value={t.id}>{t.nome}</option>)}
              </Select>
              <p className="muted">{selecao ? 'Será salvo o trecho selecionado.' : 'Será salva a página (até 2000 caracteres).'}</p>
              <Button variante="primario" onClick={() => salvar()} carregando={ocupado}>Salvar</Button>
            </>
          )}
          <Button variante="sutil" pequeno onClick={() => setAberto(false)}>Fechar</Button>
        </div>
      )}
    </span>
  )
}
