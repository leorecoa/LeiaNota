# Commercial Readiness

LeiaNota is currently a strong technical MVP. It is suitable for local demos,
technical validation, and controlled pilots, but it should not be sold as a
fully managed enterprise product without the production hardening below.

## Billing Model (data layer)

- Plans: Piloto R$ 149/month (founder price, not public), Essencial
  R$ 199/month (300 documents, 3 users) and Profissional R$ 399/month
  (1,000 documents, 10 users), seeded by migration `20261229_0011`.
- Every organization starts on a 14-day Essencial trial; existing
  organizations were backfilled into the same trial by the migration.
- Monthly processed-document usage is counted per organization. Charging,
  payment webhooks and limit enforcement are later steps; no organization
  is charged by this data layer.
- The Plano screen (read-only) shows the current plan, subscription state
  (trial, active, grace, blocked, canceled or no plan) and monthly usage
  against document and user limits, served by `GET /billing/current-plan`
  scoped to the authenticated organization.
- Asaas billing client (sandbox first): customer, subscription and
  payment operations with external-reference idempotency, timeout and
  provider errors that never expose the API key. Without
  `ASAAS_API_KEY` billing stays off with a clear error; production is
  only reached with `ASAAS_ENV=production` set explicitly.
  `GET /billing/provider-status` (authenticated) proves the key is
  accepted with a read-only lookup and creates no charge. Webhook,
  trial enforcement and the subscribe flow are later steps.

## Ready In Current MVP

- Modular FastAPI backend with thin routes, services, repositories, and schemas.
- Docker-based local environment with Postgres/pgvector, Redis, MinIO, backend, and worker.
- Upload, parsing, chunking, embeddings, semantic search, and RAG chat.
- TXT, Markdown, JSON, HTML, PDF, and DOCX parsing with source metadata.
- PostgreSQL/pgvector persistence for source documents and chunks.
- MinIO-compatible raw file storage.
- Redis-backed durable ingestion queue with separate worker process.
- Async upload jobs with status polling, retries, cancellation, and filtered history.
- Alembic migrations with offline upgrade and downgrade SQL checks.
- Backend pytest suite, frontend Playwright E2E suite, and local check script.
- Header-based tenant isolation for upload, documents, search, and chat.
- JWT auth API with users, organizations, and membership-backed tenant access.
- Frontend login, registration, saved JWT session validation, and current organization selection.
- Organization settings, member listing, pending invitations, and MVP role management.
- Tenant-scoped API keys with hashed storage, one-time secret display, listing, and revocation.
- RBAC for sensitive mutations: upload/retry/cancel, document deletion, organization management, invites, API keys, and role changes.
- MVP API token compatibility via bearer token or `X-API-Key`.
- Optional user/role headers for role-aware operational checks.
- Tenant-scoped document management UI and API.
- Retrieval controls with score threshold, metadata filters, diagnostics, and optional Cohere reranking.
- Request IDs, W3C `traceparent` propagation, duration logs, and `/metrics`.
- Best-effort persistent audit events for mutable upload and document operations.
- End-to-end local demo flow with generated fixtures and tenant isolation checks.
- Initial deployment, security, migration, API, and demo documentation.

## Partially Ready

- Authentication has real backend users, organizations, memberships, JWTs,
  frontend login, organization selection, settings screens, invite records,
  tenant API keys, and MVP role management, but still needs invite email delivery.
- RBAC covers sensitive mutations, but full role-by-action policy design for
  every endpoint and custom roles remains production hardening.
- Tenant isolation is backed by memberships for JWT requests, but Postgres RLS
  and broader attack-test coverage are still production-hardening items.
- Audit events are persisted, but retention, export, review workflows, and
  compliance policy still need product decisions.
- Cohere reranking is implemented, but retrieval quality still needs evaluation
  datasets, regression scoring, and cost/latency tuning.
- `/metrics`, request IDs, and trace context exist, but production monitoring
  still needs dashboards, alerts, and trace collection.
- Optional real database integration tests exist, but they are not enabled by
  default in CI.
- Docker Compose is strong for local/prototype operation, but cloud deployment
  hardening is still required.

## Still Required For Paid Customers

- Invite email delivery and acceptance flow.
- Full RBAC permissions for all admin and end-user actions, including custom policies.
- Rate limiting and abuse protection for upload, search, chat, and management endpoints.
- OCR for scanned PDFs.
- Hybrid lexical + vector search.
- Retrieval quality evaluation harness and acceptance thresholds.
- Backup and restore guide for Postgres and object storage.
- Audit log retention and compliance process.
- Cloud deployment hardening with TLS, secrets management, managed Postgres/Redis/object storage, and operational runbooks.
- Production monitoring dashboards, alerts, and incident response process.
- Cost controls for hosted LLM, embedding, and reranking providers.

## Suggested Product Positioning

Short description:

```text
LeiaNota is a private document intelligence API that lets teams upload internal files and ask questions with cited answers.
```

Demo promise:

```text
Upload documents, search them semantically, and ask grounded questions through a local-first RAG stack.
```

Avoid promising:

- Full enterprise security.
- Production-grade account and membership management.
- Legal, medical, or financial correctness.
- Support for every file type.
- Fully managed cloud operations.

Those become paid roadmap milestones after the MVP is hardened.
