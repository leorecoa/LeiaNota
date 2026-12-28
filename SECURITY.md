# Security Policy

## Secrets

Do not commit:

- `.env`
- API keys
- customer files
- database dumps
- MinIO data
- production credentials

If a key is exposed, rotate it immediately in the provider dashboard.
Dependabot opens weekly dependency update pull requests, and the test suite
scans tracked files for high-confidence committed-secret patterns in CI.

## Local Development

Compose binds Postgres, Redis, and MinIO to `127.0.0.1`, Redis requires a
password, and credentials come from environment variables. The defaults in
`.env.example` are for local development only.

Before production:

- change MinIO credentials
- change database credentials
- disable debug mode
- disable anonymous access
- configure a strong `JWT_SECRET_KEY`
- use JWT login with organization memberships for normal users
- use tenant-scoped API keys for integrations and revoke unused keys
- require admin role membership or admin role headers for operational endpoints such as `/metrics`
- restrict CORS
- configure HTTPS

## Reporting

For private commercial usage, handle security reports through the project owner directly.
