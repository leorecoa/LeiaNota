

# LeiaNota

Documentos e contas a pagar com conferência humana.

O LeiaNota lê notas e boletos com texto extraível, organiza os dados para a
conferência da equipe e mantém os documentos da organização pesquisáveis, com
respostas acompanhadas das fontes. Nenhum valor é aprovado sem a conferência
de uma pessoa.

Produção: https://leianota.onrender.com

## Telas

Capturas reais do sistema, com dados fictícios de demonstração.

![Contas a pagar: lista de contas e painel de conferência dos campos extraídos](docs/assets/contas-a-pagar-desktop.png)

*Contas a pagar — a conta entra, os campos são extraídos e a equipe confere
antes de aprovar.*

![Visão geral da organização](docs/assets/visao-geral-desktop.png)

*Visão geral — estado da operação e área de trabalho da organização.*

<p>
  <img src="docs/assets/login-desktop.png" alt="Tela de entrada do LeiaNota" width="640">
</p>

*Entrada — acesso da equipe à conferência da organização.*

<p>
  <img src="docs/assets/contas-a-pagar-mobile.png" alt="Contas a pagar no celular" width="320">
</p>

*No celular — a mesma conferência, em tela estreita.*

## Para quem

Empresas médias e escritórios de contabilidade que recebem notas e boletos
todos os dias e hoje conferem valor, vencimento e fornecedor na mão, um por
um. O LeiaNota lê o documento, apresenta os campos para conferência e só
deixa a conta seguir depois da aprovação de uma pessoa — a automação acelera,
quem decide continua sendo a equipe.

## Preço e piloto

- **Piloto pago:** R$ 149/mês por empresa, preço travado por 12 meses para
  quem entra no piloto.
- **Essencial:** R$ 199/mês — 300 documentos/mês, 3 usuários.
- **Profissional:** R$ 399/mês — 1.000 documentos/mês, 10 usuários.
- Toda empresa nova começa com 14 dias de período de teste.

Estado atual, sem maquiagem: sistema em produção, preço e piloto definidos e
cobrança via Asaas provada em ambiente de testes (sandbox). Ainda não há
cliente pagante e nenhuma cobrança real foi feita; a ativação da cobrança
depende da homologação completa.

## O que o sistema faz

- Extrai fornecedor, documento, valor, vencimento e linha digitável de notas e
  boletos, com campos faltantes destacados para correção.
- Permite aprovar ou rejeitar cada conta e exportar as aprovadas em CSV.
- Recusa o envio duplicado da mesma conta (mesmo fornecedor, documento e
  valor) com aviso claro, sem apagar a conta existente; após rejeição, o
  reenvio é permitido.
- Recebe documentos TXT, Markdown, HTML, JSON, PDF e DOCX, com histórico de
  processamento, repetição e cancelamento.
- Mantém a biblioteca de documentos isolada por organização.
- Busca trechos por conteúdo e responde perguntas citando as fontes.
- Controla membros, convites, papéis e chaves de integração por organização.
- Oferece páginas públicas de termos, privacidade e suporte, além de
  exportação dos dados da organização sem senhas nem chaves.
- Organiza cada empresa em plano com limite de documentos por mês e de
  usuários, começando em período de teste e contando o uso mensal. A tela
  de Plano mostra assinatura, estado e uso do mês, somente leitura. O
  cliente de cobrança Asaas já foi provado em ambiente de testes
  (sandbox), sem criar cobrança; ninguém é cobrado até a homologação.

## Identidade visual

A interface usa papel claro neutro, superfícies brancas sólidas, tinta escura,
marinho para a ação principal e verde-petróleo contido para seleção, foco e
marca. Tokens, forma e padrões proibidos estão em
[docs/IDENTIDADE_VISUAL.md](docs/IDENTIDADE_VISUAL.md).

## Architecture

```text
Frontend -> FastAPI -> Redis queue -> ingestion worker -> Services -> PostgreSQL/pgvector
                         |                              |
                         +-> MinIO raw files            +-> Ollama or OpenAI
```

Backend package layout:

```text
app/
  api/            HTTP routes and Pydantic schemas
  core/           app factory, config, logging, lifecycle
  db/             async database session
  migrations/     Alembic database migrations
  repositories/   SQL, persistence operations, and audit events
  services/       ingestion, storage, embeddings, chat
  workers/        separate ingestion worker entrypoints
```

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Supported upload content types:

- `text/plain`
- `text/markdown`
- `text/html`
- `application/xhtml+xml`
- `application/json`
- `application/pdf`
- `application/vnd.openxmlformats-officedocument.wordprocessingml.document`

## Quick Start

1. Copy environment variables:

```powershell
Copy-Item .env.example .env
```

2. Download the local Ollama models used by `.env.example`:

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

3. Start the backend stack:

```powershell
docker compose up --build
```

4. Start the frontend in another terminal:

```powershell
cd frontend
npm run dev
```

5. Open:

```text
Frontend: http://localhost:3000
API docs: http://localhost:8000/docs
```

## Demo

Run the complete local demo flow after the stack is up:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/demo_flow.ps1
```

The demo generates local PDF/DOCX/HTML fixtures under `.demo/`, uploads them with
`X-Tenant-ID`, runs search/chat, prints source metadata and retrieval
diagnostics when `DEBUG=true`, and validates that one tenant cannot retrieve
another tenant's documents.

Full walkthrough: [docs/DEMO.md](docs/DEMO.md).

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Lightweight liveness check |
| GET | `/ready` | Dependency readiness check |
| GET | `/metrics` | Prometheus-style request counters and duration sums |
| POST | `/auth/register` | Create a user, organization, owner membership, and JWT |
| POST | `/auth/login` | Authenticate with email/password and return JWT |
| GET | `/auth/me` | Inspect the current JWT identity and memberships |
| GET | `/organizations/current` | Inspect current organization settings and caller role |
| PATCH | `/organizations/current` | Rename the current organization |
| GET | `/organizations/current/members` | List organization members and roles |
| PATCH | `/organizations/current/members/{user_id}` | Update one member role |
| GET | `/organizations/current/invitations` | List organization invitations |
| POST | `/organizations/current/invitations` | Create or refresh a pending invitation |
| GET | `/organizations/current/api-keys` | List redacted tenant-scoped API keys |
| POST | `/organizations/current/api-keys` | Create a tenant-scoped API key |
| DELETE | `/organizations/current/api-keys/{api_key_id}` | Revoke a tenant-scoped API key |
| POST | `/upload` | Create an async upload processing job |
| GET | `/uploads` | List upload jobs for the current tenant |
| GET | `/uploads/{job_id}` | Inspect one upload job status |
| POST | `/uploads/{job_id}/retry` | Retry a failed upload job |
| POST | `/uploads/{job_id}/cancel` | Cancel a pending upload job |
| GET | `/documents` | List indexed documents for the current tenant |
| GET | `/documents/{document_id}` | Inspect one tenant-scoped document |
| GET | `/documents/{document_id}/chunks` | Inspect paginated chunks for a document |
| DELETE | `/documents/{document_id}` | Delete one tenant-scoped document and its chunks |
| POST | `/payables/extract` | Extract an accounts-payable record from an invoice or boleto |
| GET | `/payables` | List accounts payable for the current tenant, optionally by status |
| PATCH | `/payables/{payable_id}` | Correct extracted fields before review |
| POST | `/payables/{payable_id}/approve` | Approve a reviewed accounts-payable record |
| POST | `/payables/{payable_id}/reject` | Reject an accounts-payable record |
| GET | `/payables/export.csv` | Export accounts payable as CSV (approved by default) |
| POST | `/search` | Semantic search over indexed chunks |
| POST | `/chat` | RAG answer with sources |

Examples: [docs/API_EXAMPLES.md](docs/API_EXAMPLES.md).

Search and chat accept optional `score_threshold` and `metadata_filters` fields. When `DEBUG=true`, responses include retrieval diagnostics such as fetch size, effective threshold, filters, embedding provider, and reranker provider.

Set `RERANKER_PROVIDER=cohere`, `COHERE_API_KEY`, and optionally `COHERE_RERANK_MODEL` to rerank retrieved candidates before search/chat responses are returned.

Upload content is checked against the declared type (PDF/DOCX signatures, JSON, HTML, and UTF-8 text) before storage. Upload now stores the raw file in MinIO, returns `202 Accepted` with a `job_id`, and enqueues the job. Poll `GET /uploads/{job_id}` until the status is `completed`, `failed`, or `canceled`; completed jobs include the indexed `document_id`, while failed jobs include attempts and error details. `GET /uploads` supports filters such as `status`, `filename`, `content_type`, date range, `document_id`, `limit`, and `offset`.

Upload, upload status, documents, search, and chat accept `X-Tenant-ID` to isolate data by tenant. Anonymous access is disabled by default; it is available only with `ALLOW_ANONYMOUS_ACCESS=true` in development (`APP_ENV=development`), and any other environment refuses to start with it enabled. Without a credential, the tenant header alone does not grant access. Real auth is available through `/auth/register` and `/auth/login`, which return JWT bearer tokens backed by users, organizations, and memberships. Tenant-scoped API keys can be created under `/organizations/current/api-keys` and used with `X-API-Key`; keys are stored hashed and the raw key is shown only once. The browser session uses an httpOnly cookie; the JWT is never stored in localStorage. The frontend validates the session through `/auth/me` and sends the selected organization as `X-Tenant-ID`. The legacy shared `API_AUTH_TOKEN` path remains available for controlled deployments and compatibility.

RBAC is applied to sensitive actions: `viewer` can read, `member` can upload/retry/cancel jobs, and `owner`/`admin` can manage organization settings, API keys, invites, roles, and document deletion.

Mutable upload/document actions write best-effort audit events with tenant, optional user, roles, action, resource, and metadata.

Every response includes `X-Request-ID` and `traceparent`. Send your own `X-Request-ID` or W3C `traceparent` to correlate client logs with backend request duration logs and downstream traces.

`GET /metrics` exposes process-local Prometheus-style counters for HTTP requests and duration sums. Admin access is required by default (`METRICS_REQUIRE_ADMIN=true`); use either a JWT membership with the configured admin role or the legacy shared token plus `X-User-Roles: admin`.

## Frontend

A interface web em `frontend/` reúne entrada e criação de organização, visão
geral, contas a pagar, envio e biblioteca de documentos, busca, perguntas com
fontes e administração da organização. A sessão do navegador usa cookie
httpOnly; nenhum token ou perfil fica no armazenamento local.

Comandos úteis:

```powershell
cd frontend
npx playwright install chromium
npm run dev
npm run build
npm run test:e2e
npm run preview
```

## Development

Run local checks:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/check.ps1
```

Run only backend tests:

```powershell
venv\Scripts\python.exe -m pytest tests
```

Run database migrations:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/migrate.ps1
```

Queue modes:

```powershell
# Simple local/test mode, no Redis worker required
$env:INGESTION_QUEUE_PROVIDER="inline"

# Durable mode, used by docker compose with the worker service
$env:INGESTION_QUEUE_PROVIDER="redis"
```

Useful commands:

```powershell
docker compose up --build
docker compose down
docker compose down -v
```

`docker compose down -v` removes local database and MinIO data.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md).

## Commercial Readiness

Use these documents when preparing a public repository, demo, or paid offer:

- [docs/COMMERCIAL_READINESS.md](docs/COMMERCIAL_READINESS.md)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- [CHANGELOG.md](CHANGELOG.md)

## Publishing To GitHub

Before pushing:

```powershell
git init
git add .
git status
```

Confirm that `.env`, `venv/`, uploaded documents, database dumps, and logs are not staged.

## Security

Never commit `.env`, API keys, customer documents, or MinIO/Postgres volumes.

See [SECURITY.md](SECURITY.md).

## License

This project is proprietary by default. See [LICENSE](LICENSE).
