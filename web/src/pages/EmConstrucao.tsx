import { useLocation } from 'react-router-dom'
import { Hammer } from 'lucide-react'
import { Empty } from '../components/Empty'

/** Placeholder das telas que as próximas tarefas preenchem. */
export function EmConstrucao({ titulo, texto }: { titulo: string; texto: string }) {
  const { pathname } = useLocation()
  return (
    <div className="construcao">
      <h1>{titulo}</h1>
      <Empty icone={<Hammer size={18} strokeWidth={1.5} />} titulo="Esta tela está sendo construída" texto={texto} />
      <p className="construcao__rota mono">{pathname}</p>
    </div>
  )
}
