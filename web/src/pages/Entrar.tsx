import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { destinoSeguro } from '../api'
import { useAuth } from '../auth'
import { destinoDoPerfil } from '../navegacao'
import { MolduraAcesso } from '../components/MolduraAcesso'
import { Button, Input } from '../components/ui'

export function Entrar() {
  const { usuario, entrar } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const destino = destinoSeguro(params.get('volta'))
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={destinoDoPerfil(destino, usuario.perfil)} replace />

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      const u = await entrar(email.trim(), senha)
      navigate(destinoDoPerfil(destino, u.perfil), { replace: true })
    } catch (err) {
      setErro((err as Error).message)
      setEnviando(false)
    }
  }

  return (
    <MolduraAcesso>
      <h2>Entrar</h2>
      <form onSubmit={enviar}>
        {erro && <div className="erro-form" role="alert">{erro}</div>}
        <Input rotulo="E-mail" type="email" autoComplete="email" required autoFocus value={email} onChange={(e) => setEmail(e.target.value)} />
        <Input rotulo="Senha" type="password" autoComplete="current-password" required value={senha} onChange={(e) => setSenha(e.target.value)} />
        <Button type="submit" variante="primario" bloco carregando={enviando}>Entrar</Button>
      </form>
      <p className="acesso__troca">
        Ainda não tem conta? <Link to={`/cadastro${params.get('volta') ? `?volta=${encodeURIComponent(destino)}` : ''}`}>Criar conta</Link>
      </p>
    </MolduraAcesso>
  )
}
