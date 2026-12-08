import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Button, Input, Select } from './ui'
import { Spinner } from './Spinner'
import { useToast } from './Toast'

type Item = { id: number; nome: string }
type Semelhante = { publicacao_id: number; titulo: string; versao: number; similaridade: number }
type Analise = { sha: string; paginas: number; bloqueio: string | null; avisos: string[]; semelhantes: Semelhante[] }
type Ia = { condiz: boolean | null; titulo_detectado: string | null; motivo: string }
const VAZIO = { titulo: '', tipo_id: '', fonte_id: '', data_obra: '', url_oficial: '' }
const BASE = '/curadoria/upload'

export function EnviarPdf() {
  const toast = useToast()
  const [opcoes, setOpcoes] = useState<{ tipos: Item[]; fontes: Item[] } | null>(null)
  const [analise, setAnalise] = useState<Analise | null>(null)
  const [ia, setIa] = useState<Ia | null>(null)
  const [form, setForm] = useState(VAZIO)
  const [confirmo, setConfirmo] = useState(false)
  const [ocupado, setOcupado] = useState<'arquivo' | 'ia' | 'publicar' | null>(null)
  const [publicada, setPublicada] = useState<{ publicacao_id: number; titulo: string } | null>(null)
  const [vez, setVez] = useState(0) // limpa o input de arquivo

  useEffect(() => { api<{ tipos: Item[]; fontes: Item[] }>(`${BASE}/opcoes`).then(setOpcoes).catch((e: Error) => toast(e.message, 'erro')) }, [toast])

  async function rodar(passo: 'arquivo' | 'ia' | 'publicar', f: () => Promise<void>) {
    setOcupado(passo)
    try { await f() } catch (e) { toast((e as Error).message, 'erro') } finally { setOcupado(null) }
  }

  const escolher = (e: React.ChangeEvent<HTMLInputElement>) => {
    const arquivo = e.target.files?.[0]
    setAnalise(null); setIa(null); setConfirmo(false); setPublicada(null)
    if (!arquivo) return
    if (arquivo.size > 40 * 1024 * 1024) { toast('Arquivo maior que 40 MB.', 'erro'); return }
    rodar('arquivo', async () => setAnalise(await api<Analise>(`${BASE}/analisar`, { method: 'POST', arquivo })))
  }

  const set = (k: keyof typeof VAZIO) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setForm({ ...form, [k]: e.target.value })
    if (k === 'titulo') setIa(null) // o veredito valia para o título anterior
  }

  const conferir = () => rodar('ia', async () => setIa(await api<Ia>(`${BASE}/${analise!.sha}/ia`, { method: 'POST', body: { titulo: form.titulo.trim() } })))

  const precisaConfirmar = !!analise && (analise.avisos.length > 0 || ia?.condiz === false)

  function publicar(e: React.FormEvent) {
    e.preventDefault()
    rodar('publicar', async () => {
      const r = await api<{ publicacao_id: number; titulo: string }>(`${BASE}/${analise!.sha}/publicar`, {
        method: 'POST',
        body: { ...form, tipo_id: Number(form.tipo_id), fonte_id: Number(form.fonte_id), data_obra: form.data_obra || null, url_oficial: form.url_oficial || null, confirmar: confirmo },
      })
      setPublicada(r); setAnalise(null); setIa(null); setForm(VAZIO); setConfirmo(false); setVez(vez + 1)
    })
  }

  return (
    <div className="form-grade">
      <Input key={vez} rotulo="Arquivo PDF (até 40 MB)" type="file" accept="application/pdf,.pdf" onChange={escolher} disabled={!!ocupado} />
      <div aria-live="polite" className="form-grade">
        {ocupado === 'arquivo' && <p className="muted"><Spinner /> Lendo o PDF e comparando com o acervo…</p>}
        {publicada && <p>Publicado: <Link to={`/acervo/${publicada.publicacao_id}`}>{publicada.titulo}</Link></p>}
        {analise && (
          <div className="card ficha__bloco">
            <p><strong>{analise.bloqueio ? 'Bloqueado: duplicado' : analise.avisos.length ? 'Atenção' : 'Nenhum duplicado encontrado'}</strong> · {analise.paginas} páginas</p>
            {analise.bloqueio && <p>{analise.bloqueio}</p>}
            {analise.avisos.map((a) => <p key={a}>{a}</p>)}
            {analise.semelhantes.length > 0 && (
              <ul className="ficha__lista">
                {analise.semelhantes.map((s) => <li key={`${s.publicacao_id}-${s.versao}`}><Link to={`/acervo/${s.publicacao_id}`}>{s.titulo}</Link> <span className="muted">({Math.round(s.similaridade * 100)}% em comum, versão {s.versao})</span></li>)}
              </ul>
            )}
          </div>
        )}
      </div>
      {analise && !analise.bloqueio && (
        <form onSubmit={publicar} className="form-grade">
          <Input rotulo="Título" value={form.titulo} onChange={set('titulo')} required minLength={3} />
          <div><Button onClick={conferir} carregando={ocupado === 'ia'} disabled={form.titulo.trim().length < 3 || !!ocupado}>Conferir conteúdo com a IA</Button></div>
          <div aria-live="polite">
            {ocupado === 'ia' && <p className="muted">A IA local pode levar até um minuto.</p>}
            {ia && (
              <div className="card ficha__bloco">
                <p><strong>{ia.condiz === true ? 'IA: o conteúdo condiz com o título' : ia.condiz === false ? 'IA: o conteúdo NÃO parece ser desse título' : 'IA: sem conclusão'}</strong></p>
                {ia.titulo_detectado && <p>Título que ela leu no PDF: {ia.titulo_detectado}</p>}
                <p className="muted">{ia.motivo}</p>
              </div>
            )}
          </div>
          <Select rotulo="Tipo" value={form.tipo_id} onChange={set('tipo_id')} required>
            <option value="">Escolha</option>
            {opcoes?.tipos.map((t) => <option key={t.id} value={t.id}>{t.nome}</option>)}
          </Select>
          <Select rotulo="Fonte" value={form.fonte_id} onChange={set('fonte_id')} required>
            <option value="">Escolha</option>
            {opcoes?.fontes.map((t) => <option key={t.id} value={t.id}>{t.nome}</option>)}
          </Select>
          <Input rotulo="Data da obra (opcional)" value={form.data_obra} onChange={set('data_obra')} maxLength={40} />
          <Input rotulo="URL oficial (opcional)" type="url" value={form.url_oficial} onChange={set('url_oficial')} />
          {precisaConfirmar && <label><input type="checkbox" checked={confirmo} onChange={(e) => setConfirmo(e.target.checked)} /> Conferi os avisos e quero publicar mesmo assim</label>}
          <div><Button variante="primario" type="submit" carregando={ocupado === 'publicar'} disabled={!!ocupado || (precisaConfirmar && !confirmo)}>Publicar no acervo</Button></div>
        </form>
      )}
    </div>
  )
}
