from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# A identidade cobre todo o frontend: qualquer arquivo novo em
# frontend/src entra automaticamente neste contrato.
FRONTEND_FILES = sorted(
    path
    for path in (ROOT / "frontend/src").rglob("*")
    if path.is_file() and path.suffix in {".ts", ".tsx", ".css"}
) + [
    ROOT / "frontend/index.html",
    ROOT / "frontend/tailwind.config.ts",
    ROOT / "frontend/package.json",
    ROOT / "frontend/public/favicon.svg",
]

FORBIDDEN_PATTERNS = [
    "#020617",
    "#07111f",
    "backdrop-blur",
    "shadow-glow",
    "shadow-glass",
    "radial-gradient",
    "linear-gradient",
    "cyan-",
    "violet-",
    "slate-",
    "emerald-",
    "rose-",
    "GlassCard",
    "Sparkles",
    "Document intelligence",
    "Private RAG workflow",
    "Local-first",
    "ragresover-frontend",
]


def test_frontend_does_not_return_to_previous_visual_identity() -> None:
    violations: list[str] = []
    for path in FRONTEND_FILES:
        content = path.read_text(encoding="utf-8")
        for pattern in FORBIDDEN_PATTERNS:
            if pattern in content:
                violations.append(f"{path.relative_to(ROOT)}: {pattern}")

    assert violations == []


def test_visual_tokens_keep_approved_light_identity() -> None:
    css = (ROOT / "frontend/src/index.css").read_text(encoding="utf-8")
    tailwind = (ROOT / "frontend/tailwind.config.ts").read_text(encoding="utf-8")
    index = (ROOT / "frontend/index.html").read_text(encoding="utf-8")

    for token in ["#f4f4f1", "#111827", "#16324f", "#0f766e"]:
        assert token in css
        assert token in tailwind

    assert "color-scheme: light" in css
    assert "font-variant-numeric: tabular-nums" in css
    assert 'href="/favicon.svg"' in index
    assert 'content="#f4f4f1"' in index
