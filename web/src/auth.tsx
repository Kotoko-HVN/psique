import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { ShieldOff } from 'lucide-react'
import { api, ApiError, EVENTO_401 } from './api'
import { Empty } from './components/Empty'
import { Spinner } from './components/Spinner'

export type Perfil = 'estudante' | 'profissional' | 'curador' | 'gestor' | 'encarregado' | 'admin'

export type Usuario = {
  id: number
  nome: string
  email: string
  perfil: Perfil
  municipio_id?: number | null
  municipio?: string | null
}

type Auth = {
  usuario: Usuario | null
  carregando: boolean
  /** true após Sair: a próxima tela de login não guarda a rota da conta anterior. */
  saiu: boolean
  entrar: (email: string, senha: string) => Promise<Usuario>
  sair: () => Promise<void>
}

const Ctx = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [saiu, setSaiu] = useState(false)

  useEffect(() => {
    api<Usuario>('/auth/eu', { redirecionar401: false })
      .then(setUsuario)
      .catch((e) => {
        if (!(e instanceof ApiError && e.status === 401)) console.error(e)
      })
      .finally(() => setCarregando(false))
    // 401 em qualquer chamada: derruba só o estado (o redirecionamento é do roteador, sem recarregar a página)
    const expirou = () => setUsuario(null)
    window.addEventListener(EVENTO_401, expirou)
    return () => window.removeEventListener(EVENTO_401, expirou)
  }, [])

  const entrar = useCallback(async (email: string, senha: string) => {
    await api('/auth/entrar', { method: 'POST', body: { email, senha } })
    const u = await api<Usuario>('/auth/eu', { redirecionar401: false })
    setSaiu(false)
    setUsuario(u)
    return u
  }, [])

  const sair = useCallback(async () => {
    setSaiu(true)
    try {
      await api('/auth/sair', { method: 'POST', redirecionar401: false })
    } finally {
      setUsuario(null)
    }
  }, [])

  return <Ctx.Provider value={{ usuario, carregando, saiu, entrar, sair }}>{children}</Ctx.Provider>
}

export function useAuth(): Auth {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useAuth fora do AuthProvider')
  return ctx
}

/** Exige sessão; com `perfis`, exige também um dos perfis. */
export function Protegida({ perfis, children }: { perfis?: Perfil[]; children: ReactNode }) {
  const { usuario, carregando, saiu } = useAuth()
  const loc = useLocation()
  if (carregando) return <div className="carregando-tela"><Spinner grande rotulo="Carregando sessão" /></div>
  if (!usuario && saiu) return <Navigate to="/entrar" replace />
  if (!usuario) return <Navigate to={`/entrar?volta=${encodeURIComponent(loc.pathname + loc.search)}`} replace />
  if (perfis && !perfis.includes(usuario.perfil)) {
    return (
      <Empty
        icone={<ShieldOff size={18} strokeWidth={1.5} />}
        titulo="Esta área não faz parte do seu perfil"
        texto="Se você precisa deste acesso, peça à administração do Psique para ajustar seu perfil."
      />
    )
  }
  return <>{children}</>
}
