# Upload de PDF com validação de duplicado e de conteúdo

**Porquê:** o curador precisa publicar PDFs pelo site (hoje só pela CLI no servidor) sem colocar documento duplicado ou com conteúdo trocado.

**Abordagens:** (a) híbrida: hash + similaridade de texto + IA como alerta; (b) só IA; (c) embeddings com pgvector. Escolhida pelo dono do projeto: (a). A IA do servidor (qwen2.5:3b, CPU) é lenta e erra; embeddings pedem extensão e modelo novos.

## Fluxo

1. `POST /api/curadoria/upload/analisar` (corpo = bytes do PDF). Valida tipo e tamanho, extrai o texto, calcula SHA-256, compara com o acervo e guarda o arquivo em quarentena (`/versoes/pendentes/<sha>.pdf`, apagado após 24 h).
2. `POST /api/curadoria/upload/{sha}/ia` com o título informado. A IA lê o título dentro do PDF **sem ver o informado** e o código compara as palavras distintivas. É só alerta. (A primeira versão perguntava "condiz?" à IA: no teste com 8 casos reais ela disse sim a todos, inclusive aos 4 errados.)
3. `POST /api/curadoria/upload/{sha}/publicar` com os metadados. O servidor **refaz** as checagens de duplicado e então cria publicação, versão e páginas.

## Regras

| Situação | Resultado |
|---|---|
| SHA-256 já existe | bloqueia |
| similaridade de texto ≥ 90% | bloqueia |
| similaridade de 50% a 90% | exige "confirmo" |
| PDF sem texto (escaneado) | exige "confirmo" |
| IA diz que o título não condiz | alerta na tela |

Similaridade = trechos de 5 palavras (sem acento, minúsculas) em comum, divididos pelo menor dos dois documentos. Pega o mesmo texto em outro arquivo e documento contido em outro.

## Limites e fora do escopo

- Só `curador` e `admin`. Máximo 40 MB e 1500 páginas. Um upload analisado por vez.
- Não cria versão nova nem edição de publicação existente (continua na CLI; ligar à obra pelo Catálogo).
- A IA não bloqueia: o veredito não é gravado no servidor.
