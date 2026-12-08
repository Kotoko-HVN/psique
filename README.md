# Psique

Portal de consulta ao acervo de Referências Técnicas do CREPOP (Conselho Federal de Psicologia): busca por palavra nas 41 publicações, com a página exata para citar, edições e versões preservadas, e privacidade por padrão. Projeto integrador de Banco de Dados (EC4, SETREM 2026-2) com a Psicologia.

## Não sabe por onde começar? Leia [docs/00-COMO-USAR.md](docs/00-COMO-USAR.md)

Passo a passo para usar o site e para operar o servidor, com os comandos prontos.

**Site:** https://psique.kerlonr.com.br

## Documentação

| Documento | Conteúdo |
|---|---|
| [00-COMO-USAR](docs/00-COMO-USAR.md) | Guia simples: usar por perfil, operar o servidor, backup, o que fazer se cair |
| [01-visao-geral](docs/01-visao-geral.md) | Problema, perfis, o que o portal faz, números reais |
| [02-arquitetura](docs/02-arquitetura.md) | Containers, fluxo da busca, escolhas e comparação com o repositório de referência |
| [03-guia-do-codigo](docs/03-guia-do-codigo.md) | Mapa de pastas e onde mexer para cada mudança |
| [04-modelo-de-dados](docs/04-modelo-de-dados.md) | DER, modelo lógico, dicionário de dados, gatilhos, papéis do banco, busca FTS |
| [05-regras-e-decisoes](docs/05-regras-e-decisoes.md) | As quatro tensões do relatório e como cada regra de negócio é garantida |
| [06-api](docs/06-api.md) | Endpoints, perfis, entradas e saídas |
| [07-deploy-e-seguranca](docs/07-deploy-e-seguranca.md) | Subir do zero, segredos, túnel, camadas de segurança, limites |
| [08-testes](docs/08-testes.md) | O que cada teste cobre, como rodar, desempenho |
| [09-rastreabilidade](docs/09-rastreabilidade.md) | Requisito, tabela, código e teste dos 23 requisitos |
| [10-auditoria-seguranca](docs/10-auditoria-seguranca.md) | Achados de segurança por severidade e correções |
| [Apresentação](docs/apresentacao/Psique-apresentacao.pdf) | Slides do projeto (fonte em `docs/apresentacao/slides.html`) |

## Stack

PostgreSQL 16 (busca em texto completo `pt_unaccent`) · FastAPI + SQLAlchemy 2 + Alembic (Python 3.12) · React 18 + Vite + TypeScript + pdf.js · nginx · Docker Compose · túnel Cloudflare.
