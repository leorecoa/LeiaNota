from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dockerfile_builds_frontend_and_respects_provider_port():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM node:22-alpine AS frontend" in text
    assert 'ENV VITE_API_BASE_URL=""' in text
    assert "COPY --from=frontend /frontend/dist ./frontend/dist" in text
    assert "${PORT:-8000}" in text
    assert "python -m alembic upgrade head" in text
    assert "exec python -m uvicorn" in text


def test_render_blueprint_is_free_single_service_without_secrets():
    text = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "plan: free" in text
    assert "healthCheckPath: /health" in text
    assert "dockerCommand" not in text
    assert "INGESTION_QUEUE_PROVIDER" in text
    assert "value: inline" in text
    assert "generateValue: true" in text
    # Supabase project region for S3 request signing.
    assert "key: STORAGE_REGION" in text
    assert "value: sa-east-1" in text
    for key in (
        "DATABASE_URL",
        "STORAGE_SECRET_KEY",
        "CLOUDFLARE_API_TOKEN",
    ):
        block = text.split(f"key: {key}", 1)[1].split("key:", 1)[0]
        assert "sync: false" in block
        assert "value:" not in block


def test_frontend_defaults_to_same_origin():
    text = (ROOT / "frontend/src/lib/api.ts").read_text(encoding="utf-8")
    assert 'import.meta.env.VITE_API_BASE_URL ?? ""' in text


def test_vercel_preview_builds_frontend_without_production_api():
    import json

    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    assert config["buildCommand"] == "cd frontend && npm run build"
    assert config["outputDirectory"] == "frontend/dist"
    rewrites = config["rewrites"]
    # Every same-origin API prefix the frontend calls is answered by the
    # preview stub, never proxied to the production API.
    for prefix in (
        "/health",
        "/ready",
        "/auth/",
        "/organizations/",
        "/billing/",
        "/payables",
        "/documents",
        "/uploads",
        "/upload",
        "/search",
        "/chat",
    ):
        assert any(
            rule["source"].startswith(prefix)
            and rule["destination"] == "/api/preview-unavailable"
            for rule in rewrites
        ), prefix
    assert all("onrender.com" not in rule["destination"] for rule in rewrites)
    # SPA fallback last, so public pages and login render instead of JSON.
    assert rewrites[-1] == {"source": "/(.*)", "destination": "/index.html"}
    stub = (ROOT / "api/preview-unavailable.js").read_text(encoding="utf-8")
    assert "503" in stub
    assert "leianota.onrender.com" in stub
