import { useState } from 'react'
import { Quote } from 'lucide-react'
import { api } from '../api'
import { Button } from './ui'
import { useToast } from './Toast'

/** Busca a referência ABNT no backend e copia para a área de transferência. */
export function BotaoCitar({ publicacaoId, paginaPdf, pequeno }: { publicacaoId: number | null | undefined; paginaPdf: number; pequeno?: boolean }) {
  const toast = useToast()
  const [ocupado, setOcupado] = useState(false)
  async function citar() {
    if (!publicacaoId) return
    setOcupado(true)
    try {
      const { citacao } = await api<{ citacao: string }>(`/publicacoes/${publicacaoId}/citacao?pagina_pdf=${paginaPdf}`)
      await navigator.clipboard.writeText(citacao)
      toast('Citação ABNT copiada.', 'ok')
    } catch (e) {
      toast((e as Error).message || 'Não foi possível copiar a citação.', 'erro')
    } finally {
      setOcupado(false)
    }
  }
  return (
    <Button variante="sutil" pequeno={pequeno} onClick={citar} carregando={ocupado} disabled={!publicacaoId} title="Copiar citação ABNT">
      <Quote size={14} strokeWidth={1.5} aria-hidden="true" /> Citar
    </Button>
  )
}
