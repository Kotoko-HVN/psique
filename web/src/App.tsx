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
import { Curadoria } from './pages/Curadoria'
import { Painel } from './pages/Painel'
import { Privacidade } from './pages/Privacidade'
import { Admin } from './pages/Admin'
import { Conta } from './pages/Conta'
import { perfisDa } from './navegacao'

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
        <Route path="/curadoria" element={<Protegida perfis={perfisDa('/curadoria')}><Curadoria /></Protegida>} />
        <Route path="/painel" element={<Protegida perfis={perfisDa('/painel')}><Painel /></Protegida>} />
        <Route path="/privacidade" element={<Protegida perfis={perfisDa('/privacidade')}><Privacidade /></Protegida>} />
        <Route path="/admin" element={<Protegida perfis={perfisDa('/admin')}><Admin /></Protegida>} />
        <Route path="*" element={<Empty titulo="Página não encontrada" texto="O endereço não existe no Psique. Use o menu ao lado ou Ctrl K para ir a outra tela." />} />
      </Route>
    </Routes>
  )
}
