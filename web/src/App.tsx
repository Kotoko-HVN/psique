import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Protegida, useAuth } from './auth'
import { Layout } from './components/Layout'
import { Empty } from './components/Empty'
import { Spinner } from './components/Spinner'
import { Entrar } from './pages/Entrar'
import { Cadastro } from './pages/Cadastro'
import { Busca } from './pages/Busca'
import { Acervo } from './pages/Acervo'
import { Ficha } from './pages/Ficha'
import { Listas } from './pages/Listas'
import { Conta } from './pages/Conta'
import { EmConstrucao } from './pages/EmConstrucao'
import { perfisDa } from './navegacao'

// Placeholders: Tasks 11–13 trocam pelo componente real, mantendo rota e guarda.
const telas: { rota: string; titulo: string; texto: string; guarda?: string }[] = [
  { rota: '/curadoria', titulo: 'Curadoria', texto: 'Fila de sugestões da IA, eixos temáticos e leis pendentes.' },
  { rota: '/painel', titulo: 'Painel de uso', texto: 'Buscas por dia, termos mais procurados e uso por perfil e município.' },
  { rota: '/privacidade', titulo: 'Privacidade', texto: 'Consultas brutas, anonimização dos registros vencidos e log de acessos.' },
  { rota: '/admin', titulo: 'Admin', texto: 'Usuários, perfis e desativação de contas.' },
]

// pdf.js só é baixado ao abrir o leitor
const Leitor = lazy(() => import('./pages/Leitor').then((m) => ({ default: m.Leitor })))

function Inicio() {
  const { usuario, carregando } = useAuth()
  if (carregando) return <div className="carregando-tela"><Spinner grande /></div>
  return <Navigate to={usuario ? '/busca' : '/entrar'} replace />
}

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Inicio />} />
      <Route path="/entrar" element={<Entrar />} />
      <Route path="/cadastro" element={<Cadastro />} />
      <Route element={<Protegida><Layout /></Protegida>}>
        <Route path="/busca" element={<Protegida perfis={perfisDa('/busca')}><Busca /></Protegida>} />
        <Route path="/ler/:versaoId/:pagina" element={<Protegida perfis={perfisDa('/busca')}><Suspense fallback={<div className="carregando-tela"><Spinner grande rotulo="Abrindo o leitor" /></div>}><Leitor /></Suspense></Protegida>} />
        <Route path="/acervo" element={<Protegida><Acervo /></Protegida>} />
        <Route path="/acervo/:id" element={<Protegida><Ficha /></Protegida>} />
        <Route path="/listas" element={<Protegida perfis={perfisDa('/listas')}><Listas /></Protegida>} />
        <Route path="/conta" element={<Protegida><Conta /></Protegida>} />
        {telas.map(({ rota, titulo, texto, guarda }) => (
          <Route
            key={rota}
            path={rota}
            element={<Protegida perfis={perfisDa(guarda ?? rota)}><EmConstrucao titulo={titulo} texto={texto} /></Protegida>}
          />
        ))}
        <Route path="*" element={<Empty titulo="Página não encontrada" texto="O endereço não existe no Psique. Use o menu ao lado ou Ctrl K para ir a outra tela." />} />
      </Route>
    </Routes>
  )
}
