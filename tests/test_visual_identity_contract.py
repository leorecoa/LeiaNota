from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# Superfícies já migradas. A lista cresce a cada bloco da identidade e,
# ao final, passa a cobrir todo o frontend.
MIGRATED_PATHS = [
    "frontend/index.html",
    "frontend/tailwind.config.ts",
    "frontend/src/index.css",
    "frontend/src/App.tsx",
    "frontend/src/components/layout/AppShell.tsx",
    "frontend/src/components/layout/Sidebar.tsx",
    "frontend/src/components/layout/Topbar.tsx",
    "frontend/src/components/contas-a-pagar/PayableReviewPanel.tsx",
    "frontend/src/components/contas-a-pagar/PayableRow.tsx",
    "frontend/src/components/contas-a-pagar/payablePresentation.ts",
    "frontend/src/components/ui/Button.tsx",
    "frontend/src/components/ui/EmptyState.tsx",
    "frontend/src/components/ui/ErrorState.tsx",
    "frontend/src/components/ui/GlassCard.tsx",
    "frontend/src/components/ui/Input.tsx",
    "frontend/src/components/ui/LoadingState.tsx",
    "frontend/src/components/ui/StatusBadge.tsx",
    "frontend/src/components/ui/Textarea.tsx",
    "frontend/src/pages/Login.tsx",
    "frontend/src/pages/Payables.tsx",
    "frontend/src/pages/PublicPages.tsx",
    "frontend/src/pages/Dashboard.tsx",
    "frontend/src/pages/Documents.tsx",
    "frontend/src/pages/Upload.tsx",
    "frontend/src/components/rag/UploadPanel.tsx",
    "frontend/src/components/rag/UploadHistoryPanel.tsx",
    "frontend/src/lib/types.ts",
    "frontend/src/lib/utils.ts",
    "frontend/src/pages/Search.tsx",
    "frontend/src/pages/Chat.tsx",
    "frontend/src/pages/Organization.tsx",
    "frontend/src/components/rag/SearchPanel.tsx",
    "frontend/src/components/rag/ChatPanel.tsx",
    "frontend/src/components/rag/ChatMessage.tsx",
    "frontend/src/components/rag/SearchResultCard.tsx",
    "frontend/src/components/rag/SourceCard.tsx",
    "frontend/src/components/rag/SourcesPanel.tsx",
    "frontend/src/components/organizacao/ApiKeysPanel.tsx",
    "frontend/src/components/organizacao/InvitationsPanel.tsx",
    "frontend/src/components/organizacao/MembersPanel.tsx",
    "frontend/src/components/organizacao/OrganizationAccessPanel.tsx",
    "frontend/src/components/organizacao/organizationPresentation.ts",
]

FORBIDDEN_PATTERNS = [
    "#020617",
    "#07111f",
    "backdrop-blur",
    "shadow-glow",
    "radial-gradient",
    "linear-gradient",
    "cyan-",
    "violet-",
    "Sparkles",
    "Document intelligence",
    "Private RAG workflow",
    "Local-first",
]


def test_migrated_surfaces_do_not_return_to_previous_visual_identity() -> None:
    violations: list[str] = []
    for relative_path in MIGRATED_PATHS:
        content = (ROOT / relative_path).read_text(encoding="utf-8")
        for pattern in FORBIDDEN_PATTERNS:
            if pattern in content:
                violations.append(f"{relative_path}: {pattern}")

    assert violations == []


def test_visual_tokens_keep_approved_light_identity() -> None:
    css = (ROOT / "frontend/src/index.css").read_text(encoding="utf-8")
    tailwind = (ROOT / "frontend/tailwind.config.ts").read_text(encoding="utf-8")

    for token in ["#f4f4f1", "#111827", "#16324f", "#0f766e"]:
        assert token in css
        assert token in tailwind

    assert "color-scheme: light" in css
    assert "font-variant-numeric: tabular-nums" in css
