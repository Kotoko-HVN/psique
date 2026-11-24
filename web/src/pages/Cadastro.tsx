import { useEffect, useId, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'
import { api, ApiError, destinoSeguro } from '../api'
import { useAuth } from '../auth'
import { MolduraAcesso } from '../components/MolduraAcesso'
import { useToast } from '../components/Toast'
import { Button, Input } from '../components/ui'

type Municipio = { id: number; nome: string }

const PERFIS = [
  { valor: 'profissional', rotulo: 'Profissional', dica: 'Atuo em política pública' },
  { valor: 'estudante', rotulo: 'Estudante', dica: 'Graduação ou pós' },
] as const

export function Cadastro() {
  const { usuario, entrar } = useAuth()
  const avisar = useToast()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const destino = destinoSeguro(params.get('volta'))
  const [nome, setNome] = useState('')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [perfil, setPerfil] = useState<string>('profissional')
  const [municipio, setMunicipio] = useState<Municipio | null>(null)
  const [erros, setErros] = useState<Record<string, string>>({})
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={destino} replace />

  async function enviar(e: FormEvent) {
    e.preventDefault()
    const novos: Record<string, string> = {}
    if (!nome.trim()) novos.nome = 'Informe seu nome.'
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) novos.email = 'Informe um e-mail válido.'
    if (senha.length < 10) novos.senha = 'A senha precisa ter pelo menos 10 caracteres.'
    if (!municipio) novos.municipio = 'Escolha seu município na lista.'
    setErros(novos)
    setErro(null)
    if (!municipio || Object.keys(novos).length) return

    setEnviando(true)
    try {
      await api('/auth/cadastro', {
        method: 'POST',
        body: { nome: nome.trim(), email: email.trim(), senha, perfil, municipio_id: municipio.id },
      })
      await entrar(email.trim(), senha)
      avisar('Conta criada.', 'ok')
      navigate(destino, { replace: true })
    } catch (err) {
      setErro(err instanceof ApiError && err.status === 409 ? 'Já existe uma conta com este e-mail. Entre com ela.' : (err as Error).message)
      setEnviando(false)
    }
  }

  const volta = params.get('volta') ? `?volta=${encodeURIComponent(destino)}` : ''

  return (
    <MolduraAcesso>
      <h2>Criar conta</h2>
      <form onSubmit={enviar} noValidate>
        {erro && <div className="erro-form" role="alert">{erro}</div>}
        <Input rotulo="Nome" autoComplete="name" value={nome} onChange={(e) => setNome(e.target.value)} erro={erros.nome} autoFocus />
        <Input rotulo="E-mail" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} erro={erros.email} />
        <Input
          rotulo="Senha" type="password" autoComplete="new-password" minLength={10}
          value={senha} onChange={(e) => setSenha(e.target.value)}
          ajuda="Pelo menos 10 caracteres. Uma frase curta funciona bem." erro={erros.senha}
        />
        <fieldset className="campo campo--grupo">
          <legend className="campo__rotulo">Perfil</legend>
          <div className="perfis">
            {PERFIS.map((p) => (
              <label key={p.valor}>
                <input type="radio" name="perfil" value={p.valor} checked={perfil === p.valor} onChange={() => setPerfil(p.valor)} />
                {p.rotulo}
                <small>{p.dica}</small>
              </label>
            ))}
          </div>
        </fieldset>
        <MunicipioCombo valor={municipio} onChange={setMunicipio} erro={erros.municipio} />
        <div className="aviso">
          <ShieldAlert size={16} strokeWidth={1.75} aria-hidden="true" />
          <p>
            <strong>Não registre dados de pessoas atendidas.</strong> Suas buscas ficam guardadas por 90 dias para estatística de uso e depois perdem a identificação.
          </p>
        </div>
        <Button type="submit" variante="primario" bloco carregando={enviando}>Criar conta</Button>
      </form>
      <p className="acesso__troca">
        Já tem conta? <Link to={`/entrar${volta}`}>Entrar</Link>
      </p>
    </MolduraAcesso>
  )
}

/** Autocomplete de município (padrão combobox ARIA 1.2). */
function MunicipioCombo({ valor, onChange, erro }: { valor: Municipio | null; onChange: (m: Municipio | null) => void; erro?: string }) {
  const id = useId()
  const [texto, setTexto] = useState('')
  const [opcoes, setOpcoes] = useState<Municipio[]>([])
  const [aberto, setAberto] = useState(false)
  const [ativo, setAtivo] = useState(0)

  const termo = texto.trim()
  useEffect(() => {
    if (termo.length < 2 || termo === valor?.nome) {
      setOpcoes([])
      return
    }
    const ctrl = new AbortController()
    const t = setTimeout(() => {
      api<Municipio[]>(`/municipios?q=${encodeURIComponent(termo)}`, { signal: ctrl.signal, redirecionar401: false })
        .then((r) => { setOpcoes(r.slice(0, 8)); setAtivo(0); setAberto(true) })
        .catch(() => setOpcoes([]))
    }, 150)
    return () => { clearTimeout(t); ctrl.abort() }
  }, [termo, valor])

  const escolher = (m: Municipio) => {
    onChange(m)
    setTexto(m.nome)
    setAberto(false)
  }

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (!aberto || !opcoes.length) return
    if (e.key === 'ArrowDown') { e.preventDefault(); setAtivo((a) => (a + 1) % opcoes.length) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setAtivo((a) => (a - 1 + opcoes.length) % opcoes.length) }
    else if (e.key === 'Enter') { e.preventDefault(); escolher(opcoes[ativo]) }
    else if (e.key === 'Escape') { e.preventDefault(); setAberto(false) }
  }

  const visivel = aberto && opcoes.length > 0
  return (
    <div className="combo">
      <Input
        id={id}
        rotulo="Município"
        ajuda="Onde você atua ou estuda. Entra só em estatísticas agregadas."
        erro={erro}
        value={texto}
        onChange={(e) => { setTexto(e.target.value); if (valor) onChange(null) }}
        onKeyDown={onKeyDown}
        onBlur={() => setAberto(false)}
        onFocus={() => { if (opcoes.length) setAberto(true) }}
        role="combobox"
        aria-expanded={visivel}
        aria-controls={`${id}-lista`}
        aria-autocomplete="list"
        aria-activedescendant={visivel ? `${id}-op-${ativo}` : undefined}
        autoComplete="off"
        placeholder="Comece a digitar, ex.: Pelotas"
      />
      {visivel && (
        <ul className="combo__lista" id={`${id}-lista`} role="listbox" aria-label="Municípios">
          {opcoes.map((m, i) => (
            <li
              key={m.id}
              id={`${id}-op-${i}`}
              role="option"
              aria-selected={i === ativo}
              className="combo__opcao"
              // mousedown + preventDefault: escolhe antes do blur fechar a lista
              onMouseDown={(e) => { e.preventDefault(); escolher(m) }}
              onMouseMove={() => setAtivo(i)}
            >
              {m.nome}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
