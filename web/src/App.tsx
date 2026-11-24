import { Navigate, Route, Routes } from 'react-router-dom'
import { Protegida, useAuth } from './auth'
import { Layout } from './components/Layout'
import { Empty } from './components/Empty'
import { Spinner } from './components/Spinner'
import { Entrar } from './pages/Entrar'
import { Cadastro } from './pages/Cadastro'
import { Busca } from './pages/Busca'
import { Leitor } from './pages/Leitor'
import { EmConstrucao } from './pages/EmConstrucao'
import { perfisDa } from './navegacao'

// Placeholders: Tasks 11–13 trocam pelo componente real, mantendo rota e guarda.
const telas: { rota: string; titulo: string; texto: string; guarda?: string }[] = [
  { rota: '/acervo', titulo: 'Acervo', texto: 'Lista das 41 publicações, com versões, eixos e leis citadas.' },
  { rota: '/acervo/:id', titulo: 'Publicação', texto: 'Ficha da publicação: versões, edições e leis citadas.', guarda: '/acervo' },
  { rota: '/listas', titulo: 'Minhas listas', texto: 'Trechos que você guardou para citar, organizados em listas.' },
  { rota: '/curadoria', titulo: 'Curadoria', texto: 'Fila de sugestões da IA, eixos temáticos e leis pendentes.' },
  { rota: '/painel', titulo: 'Painel de uso', texto: 'Buscas por dia, termos mais procurados e uso por perfil e município.' },
  { rota: '/privacidade', titulo: 'Privacidade', texto: 'Consultas brutas, anonimização dos registros vencidos e log de acessos.' },
  { rota: '/admin', titulo: 'Admin', texto: 'Usuários, perfis e desativação de contas.' },
  { rota: '/conta', titulo: 'Conta', texto: 'Seus dados e o histórico das suas buscas, com opção de apagar.' },
]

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
        <Route path="/ler/:versaoId/:pagina" element={<Protegida perfis={perfisDa('/busca')}><Leitor /></Protegida>} />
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
