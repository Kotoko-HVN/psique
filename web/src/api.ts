// Cliente único da API: cookie de sessão + header anti-CSRF exigido pelo backend.

export class ApiError extends Error {
  constructor(public status: number, message: string, public detalhe?: unknown) {
    super(message)
  }
}

type Opcoes = {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
  /** Corpo binário enviado como está (upload de PDF). */
  arquivo?: Blob
  /** false: 401 só lança erro (ex.: /auth/eu ao abrir o app). */
  redirecionar401?: boolean
}

export const EVENTO_401 = 'psique:sessao-expirada'
const PUBLICAS = ['/entrar', '/cadastro']

function mensagem(status: number, dados: unknown): string {
  const detail = (dados as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  // FastAPI 422: lista de {loc, msg}
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg)
  if (status === 403) return 'Seu perfil não tem acesso a isto.'
  if (status === 404) return 'Não encontrado.'
  if (status === 429) return 'Muitas tentativas. Aguarde um pouco e tente de novo.'
  if (status >= 500) return 'O servidor falhou ao responder. Tente de novo em instantes.'
  return `Erro ${status}.`
}

export async function api<T>(path: string, { method = 'GET', body, arquivo, signal, redirecionar401 = true }: Opcoes = {}): Promise<T> {
  let resp: Response
  try {
    resp = await fetch(`/api${path}`, {
      method,
      signal,
      credentials: 'include',
      headers: {
        'X-Requested-With': 'psique',
        ...(arquivo ? { 'Content-Type': 'application/pdf' } : body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: arquivo ?? (body !== undefined ? JSON.stringify(body) : undefined),
    })
  } catch (e) {
    if ((e as Error).name === 'AbortError') throw e
    throw new ApiError(0, 'Sem conexão com o servidor. Verifique a rede.')
  }

  const tipo = resp.headers.get('content-type') ?? ''
  const dados = resp.status === 204 ? null : tipo.includes('application/json') ? await resp.json() : await resp.text()

  if (resp.status === 401 && redirecionar401 && !PUBLICAS.includes(location.pathname)) {
    // sem location.assign: recarregar a página apagava formulários e a rota da conta anterior vazava no ?volta
    window.dispatchEvent(new Event(EVENTO_401))
  }
  if (!resp.ok) throw new ApiError(resp.status, mensagem(resp.status, dados), dados)
  return dados as T
}

/** Aceita só caminhos internos ("/x"), nunca "//host" ou "/\host" (open redirect). */
export function destinoSeguro(volta: string | null, padrao = '/busca'): string {
  return volta && /^\/(?![/\\])/.test(volta) ? volta : padrao
}
