import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ChevronDown, ChevronUp, CircleAlert, ExternalLink, ZoomIn, ZoomOut } from 'lucide-react'
import { getDocument, GlobalWorkerOptions, type PDFDocumentLoadingTask } from 'pdfjs-dist'
import { EventBus, PDFFindController, PDFLinkService, PDFViewer } from 'pdfjs-dist/web/pdf_viewer.mjs'
import 'pdfjs-dist/web/pdf_viewer.css'
import { api } from '../api'
import { Button } from '../components/ui'
import { Empty } from '../components/Empty'
import { Spinner } from '../components/Spinner'
import { BotaoCitar } from '../components/BotaoCitar'
import { SalvarTrecho } from '../components/SalvarTrecho'
import { FaixaVigencia } from '../components/FaixaVigencia'
import { Badge } from '../components/Badge'

// ?v=2: invalida o worker antigo que ficou em cache (imutável) servido como octet-stream
GlobalWorkerOptions.workerSrc = new URL('pdfjs-dist/build/pdf.worker.min.mjs', import.meta.url).toString() + '?v=2'

type InfoPagina = { numero_pdf: number; numero_impresso: number | null; vigente: boolean; versao_atual_id: number | null; publicacao_id?: number }
type Ficha = {
  titulo: string; edicao?: string | null; data_obra?: string | null; eh_edicao_atual: boolean; vigente_versao: number | null
  url_oficial?: string | null; data_conferencia_fonte?: string | null
  versoes: { id: number; vigente: boolean; data_coleta?: string | null }[]
  edicoes: { publicacao_id: number; atual: boolean }[]
}

const dataBR = (iso: string) => new Date(iso).toLocaleDateString('pt-BR', { timeZone: 'UTC' })

export function Leitor() {
  const { versaoId = '', pagina: paginaUrl = '1' } = useParams()
  const [params] = useSearchParams()
  const q = params.get('q') ?? ''
  const pubParam = Number(params.get('pub')) || null
  const paginaInicial = Number(paginaUrl) || 1

  const caixa = useRef<HTMLDivElement>(null)
  const visor = useRef<HTMLDivElement>(null)
  const pdfViewer = useRef<PDFViewer | null>(null)
  const bus = useRef<EventBus | null>(null)
  const [estado, setEstado] = useState<'carregando' | 'ok' | 'erro'>('carregando')
  const [erro, setErro] = useState('')
  const [pagina, setPagina] = useState(paginaInicial)
  const [total, setTotal] = useState(0)
  const [info, setInfo] = useState<InfoPagina | null>(null)
  const [ficha, setFicha] = useState<Ficha | null>(null)
  const [ocorrencias, setOcorrencias] = useState<{ current: number; total: number } | null>(null)
  const [selecao, setSelecao] = useState('')

  // monta o visualizador e abre o PDF na página pedida, com q destacado
  useEffect(() => {
    if (!caixa.current || !visor.current) return
    setEstado('carregando')
    const eventBus = new EventBus()
    const linkService = new PDFLinkService({ eventBus })
    const findController = new PDFFindController({ linkService, eventBus })
    const viewer = new PDFViewer({ container: caixa.current, viewer: visor.current, eventBus, linkService, findController })
    linkService.setViewer(viewer)
    pdfViewer.current = viewer
    bus.current = eventBus

    eventBus.on('pagesinit', () => {
      viewer.currentScaleValue = 'page-width'
      viewer.currentPageNumber = Math.min(paginaInicial, viewer.pagesCount)
      setTotal(viewer.pagesCount)
      setEstado('ok')
      if (q) eventBus.dispatch('find', { source: window, type: '', query: q, caseSensitive: false, entireWord: false, highlightAll: true, findPrevious: false, matchDiacritics: true })
    })
    eventBus.on('pagechanging', (e: { pageNumber: number }) => setPagina(e.pageNumber))
    const contar = (e: { matchesCount: { current: number; total: number } }) => setOcorrencias(e.matchesCount)
    eventBus.on('updatefindmatchescount', contar)
    eventBus.on('updatefindcontrolstate', contar)

    const tarefa: PDFDocumentLoadingTask = getDocument({
      url: `/api/versoes/${encodeURIComponent(versaoId)}/pdf`,
      withCredentials: true,
      // arquivos copiados de node_modules por scripts/copiar-pdfjs.mjs
      cMapUrl: '/pdfjs/cmaps/', cMapPacked: true, standardFontDataUrl: '/pdfjs/standard_fonts/', wasmUrl: '/pdfjs/wasm/',
    })
    tarefa.promise
      .then((doc) => { viewer.setDocument(doc); linkService.setDocument(doc, null) })
      .catch((e: { status?: number; message?: string }) => {
        setErro(e.status === 404 ? 'Este PDF não está disponível.' : e.status === 403 ? 'Seu perfil não tem acesso a este PDF.' : 'Não foi possível abrir o PDF. Tente de novo em instantes.')
        setEstado('erro')
      })
    return () => { tarefa.destroy(); pdfViewer.current = null; bus.current = null }
  }, [versaoId, paginaInicial, q])

  // dados da página atual: número impresso e vigência
  useEffect(() => {
    if (estado !== 'ok') return
    const ctl = new AbortController()
    api<InfoPagina>(`/versoes/${versaoId}/paginas/${pagina}`, { signal: ctl.signal }).then(setInfo).catch(() => {})
    return () => ctl.abort()
  }, [versaoId, pagina, estado])

  const publicacaoId = info?.publicacao_id ?? pubParam
  useEffect(() => {
    if (!publicacaoId) return
    api<Ficha>(`/publicacoes/${publicacaoId}`).then(setFicha).catch(() => {})
  }, [publicacaoId])

  // última seleção dentro do PDF (o clique no botão Salvar não deve perdê-la)
  useEffect(() => {
    const onSel = () => {
      const s = window.getSelection()
      if (s && !s.isCollapsed && caixa.current?.contains(s.anchorNode)) setSelecao(s.toString())
      else if (s?.isCollapsed) setSelecao('')
    }
    document.addEventListener('selectionchange', onSel)
    return () => document.removeEventListener('selectionchange', onSel)
  }, [])

  const achar = useCallback((anterior: boolean) => {
    if (q) bus.current?.dispatch('find', { source: window, type: 'again', query: q, caseSensitive: false, entireWord: false, highlightAll: true, findPrevious: anterior, matchDiacritics: true })
  }, [q])
  const ir = (n: number) => { if (pdfViewer.current) pdfViewer.current.currentPageNumber = Math.max(1, Math.min(n, total)) }
  const zoom = (f: number) => { const v = pdfViewer.current; if (v) v.currentScale = Math.min(4, Math.max(0.4, v.currentScale * f)) }

  // n / N: ocorrência seguinte / anterior
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (/INPUT|TEXTAREA|SELECT/.test((e.target as HTMLElement).tagName) || e.metaKey || e.ctrlKey) return
      if (e.key === 'n') achar(false)
      else if (e.key === 'N') achar(true)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [achar])

  // vigência vem da ficha (não depende da página existir na versão, ex.: /ler/6/99)
  const versaoAtual = ficha?.versoes.find((v) => v.id === Number(versaoId))
  const versaoVigente = versaoAtual ? versaoAtual.vigente : info?.vigente
  const edicaoAtual = ficha?.eh_edicao_atual ?? true
  const anoDe = (t?: string | null) => t?.match(/\d{4}/)?.[0] ?? null
  const ano = anoDe(ficha?.data_obra) ?? anoDe(versaoAtual?.data_coleta)
  const destinoFaixa = versaoVigente === false
    ? (ficha?.vigente_versao ?? info?.versao_atual_id ? `/ler/${ficha?.vigente_versao ?? info?.versao_atual_id}/${pagina}${q ? `?q=${encodeURIComponent(q)}&` : '?'}pub=${publicacaoId}` : null)
    : (() => { const e = ficha?.edicoes.find((x) => x.atual); return e ? `/acervo/${e.publicacao_id}` : null })()
  const impressa = info?.numero_impresso != null && info.numero_impresso !== pagina ? ` (impressa ${info.numero_impresso})` : ''

  return (
    <div className="leitor">
      <header className="leitor__barra">
        <Link className="btn btn--sutil btn--pequeno" to={q ? `/busca?q=${encodeURIComponent(q)}` : '/busca'}>← Resultados</Link>
        <span className="mono leitor__pagina" aria-live="polite">p. {pagina}{total ? `/${total}` : ''}{impressa}</span>
        <Button variante="sutil" pequeno icone aria-label="Página anterior" onClick={() => ir(pagina - 1)} disabled={pagina <= 1}><ChevronUp size={16} strokeWidth={1.5} /></Button>
        <Button variante="sutil" pequeno icone aria-label="Próxima página" onClick={() => ir(pagina + 1)} disabled={!total || pagina >= total}><ChevronDown size={16} strokeWidth={1.5} /></Button>
        <Button variante="sutil" pequeno icone aria-label="Diminuir zoom" onClick={() => zoom(0.85)}><ZoomOut size={16} strokeWidth={1.5} /></Button>
        <Button variante="sutil" pequeno icone aria-label="Aumentar zoom" onClick={() => zoom(1.15)}><ZoomIn size={16} strokeWidth={1.5} /></Button>
        {q && (
          <span className="leitor__achar">
            <span className="mono muted">{ocorrencias && ocorrencias.total ? `${ocorrencias.current}/${ocorrencias.total}` : '0'}</span>
            <Button variante="sutil" pequeno onClick={() => achar(true)} aria-keyshortcuts="Shift+N" title="Ocorrência anterior (N)">Anterior</Button>
            <Button variante="sutil" pequeno onClick={() => achar(false)} aria-keyshortcuts="n" title="Próxima ocorrência (n)">Próxima</Button>
          </span>
        )}
        <span className="leitor__espaco" />
        {ficha?.url_oficial && (
          <a className="btn btn--sutil btn--pequeno" aria-label="Fonte oficial" href={ficha.url_oficial} target="_blank" rel="noopener noreferrer">
            <ExternalLink size={14} strokeWidth={1.5} aria-hidden="true" /> <span className="leitor__rot">Fonte oficial</span>
            {ficha.data_conferencia_fonte && <span className="mono muted">conferido em {dataBR(ficha.data_conferencia_fonte)}</span>}
          </a>
        )}
        <BotaoCitar publicacaoId={publicacaoId} paginaPdf={pagina} pequeno />
        <SalvarTrecho versaoId={Number(versaoId)} paginaPdf={pagina} selecao={selecao} pequeno />
      </header>
      {ficha && (
        <div className="leitor__titulo">
          <strong>{ficha.titulo}</strong>
          <span className="muted">{[ficha.edicao, ficha.data_obra].filter(Boolean).join(' · ')}</span>
          {versaoVigente && edicaoAtual ? <Badge variante="vigente" /> : <Badge variante="anterior">{`Anterior${ano ? ` · ${ano}` : ''}`}</Badge>}
        </div>
      )}
      {(versaoVigente === false || !edicaoAtual) && <FaixaVigencia tipo={versaoVigente === false ? 'versao' : 'edicao'} ano={ano} destino={destinoFaixa} />}

      <div className="leitor__palco">
        {estado === 'carregando' && <div className="leitor__estado" role="status"><Spinner grande rotulo="Abrindo o PDF" /><div className="sk sk--pagina" aria-hidden="true" /></div>}
        {estado === 'erro' && <div className="leitor__estado"><Empty icone={<CircleAlert size={28} strokeWidth={1.25} />} titulo="Não foi possível abrir o PDF" texto={erro} acao={<Link className="btn" to="/busca">Voltar à busca</Link>} /></div>}
        <div ref={caixa} className="leitor__caixa" tabIndex={0} aria-label="Documento PDF">
          <div ref={visor} className="pdfViewer" />
        </div>
      </div>
    </div>
  )
}
