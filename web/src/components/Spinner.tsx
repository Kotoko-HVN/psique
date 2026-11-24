export function Spinner({ grande, rotulo = 'Carregando' }: { grande?: boolean; rotulo?: string }) {
  return <span className={`spinner${grande ? ' spinner--grande' : ''}`} role="status" aria-label={rotulo} />
}
