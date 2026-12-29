import { useCallback, useEffect, useMemo, useState } from "react";

import { ApiError, getHealth, getMe, getReady, logout } from "./lib/api";
import type {
  ActivityItem,
  AuthTokenResponse,
  AuthUser,
  ChatResponse,
  HealthResponse,
  ReadyResponse,
  RetrievalDiagnostics,
  SearchResponse,
  UploadJobResponse,
} from "./lib/types";
import { createActivityId, getProviderLabel } from "./lib/utils";
import { AppShell } from "./components/layout/AppShell";
import type { PageKey } from "./components/layout/Sidebar";
import { Chat } from "./pages/Chat";
import { Dashboard } from "./pages/Dashboard";
import { Documents } from "./pages/Documents";
import { LoginPage } from "./pages/Login";
import { OrganizationPage } from "./pages/Organization";
import { Payables } from "./pages/Payables";
import { PlanPage } from "./pages/Plan";
import { PublicPage, publicPageFromPath } from "./pages/PublicPages";
import { SearchPage } from "./pages/Search";
import { Upload } from "./pages/Upload";

const pageCopy: Record<PageKey, { title: string; subtitle: string }> = {
  dashboard: {
    title: "Visão geral",
    subtitle: "Documentos e contas da sua organização.",
  },
  payables: {
    title: "Contas a pagar",
    subtitle: "Extração e conferência de notas e boletos.",
  },
  upload: {
    title: "Enviar documento",
    subtitle: "Notas, boletos e arquivos com texto extraível.",
  },
  documents: {
    title: "Documentos",
    subtitle: "Documentos enviados pela sua organização.",
  },
  search: {
    title: "Busca",
    subtitle: "Encontre trechos nos documentos da organização.",
  },
  chat: {
    title: "Perguntas",
    subtitle: "Respostas com as fontes dos documentos.",
  },
  organization: {
    title: "Organização",
    subtitle: "Membros, convites e acesso da organização.",
  },
  plan: { title: "Plano", subtitle: "Assinatura, limites e uso do mês." },
};

function isReadyResponse(value: unknown): value is ReadyResponse {
  if (!value || typeof value !== "object") {
    return false;
  }
  const candidate = value as Partial<ReadyResponse>;
  return (
    typeof candidate.status === "string" &&
    typeof candidate.database === "string" &&
    typeof candidate.storage === "string" &&
    typeof candidate.env === "string" &&
    typeof candidate.version === "string"
  );
}

function extractReadyFromError(error: unknown): ReadyResponse | null {
  if (!(error instanceof ApiError)) {
    return null;
  }

  const payload = error.payload;
  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = (payload as { detail?: unknown }).detail;
    if (isReadyResponse(detail)) {
      return detail;
    }
  }

  return null;
}

function readStoredTenant(): string {
  return window.localStorage.getItem("ragresover.tenant") ?? "tenant-demo";
}

// Session lives in an httpOnly cookie set by the API. The JWT and the
// user profile are never persisted in localStorage; legacy keys from
// older versions are purged on load.
function purgeLegacySessionKeys(): void {
  window.localStorage.removeItem("ragresover.token");
  window.localStorage.removeItem("ragresover.user");
}

function selectTenant(user: AuthUser, preferredTenantId: string): string {
  const memberships = user.organizations;
  if (memberships.some((membership) => membership.organization_id === preferredTenantId)) {
    return preferredTenantId;
  }
  return memberships[0]?.organization_id ?? preferredTenantId;
}

export default function App() {
  const publicPage = publicPageFromPath(window.location.pathname);
  if (publicPage) {
    return <PublicPage page={publicPage} />;
  }
  return <AuthenticatedApp />;
}

function AuthenticatedApp() {
  const [currentPage, setCurrentPage] = useState<PageKey>("dashboard");
  const [tenantId, setTenantId] = useState(readStoredTenant);
  const [apiToken, setApiToken] = useState("");
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [ready, setReady] = useState<ReadyResponse | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [documentsCount, setDocumentsCount] = useState(0);
  const [activeProvider, setActiveProvider] = useState("Configurado no sistema");
  const [activities, setActivities] = useState<ActivityItem[]>([]);

  useEffect(() => {
    window.localStorage.setItem("ragresover.tenant", tenantId);
  }, [tenantId]);

  const clearSession = useCallback(() => {
    void logout().catch(() => undefined);
    setApiToken("");
    setAuthUser(null);
    setTenantId("tenant-demo");
    setCurrentPage("dashboard");
  }, []);

  const applyAuthResponse = useCallback(
    (response: AuthTokenResponse) => {
      const nextTenant = selectTenant(response.user, tenantId);
      // Cookie session marker only; the JWT itself stays in the
      // httpOnly cookie and is never stored by the frontend.
      setApiToken("cookie-session");
      setAuthUser(response.user);
      setTenantId(nextTenant);
      setCurrentPage("dashboard");
    },
    [tenantId],
  );

  useEffect(() => {
    purgeLegacySessionKeys();
    let active = true;
    setIsCheckingAuth(true);

    getMe({ tenantId })
      .then((user) => {
        if (!active) {
          return;
        }
        setAuthUser(user);
        setApiToken("cookie-session");
        setTenantId((currentTenant) => selectTenant(user, currentTenant));
      })
      .catch((caught) => {
        if (!active) {
          return;
        }
        console.warn(caught instanceof Error ? caught.message : "Sessao expirada.");
        setApiToken("");
        setAuthUser(null);
      })
      .finally(() => {
        if (active) {
          setIsCheckingAuth(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const addActivity = useCallback((item: Omit<ActivityItem, "id">) => {
    setActivities((current) => [
      { ...item, id: createActivityId() },
      ...current,
    ].slice(0, 8));
  }, []);

  const refreshStatus = useCallback(async () => {
    setIsRefreshing(true);
    setStatusError(null);

    try {
      const nextHealth = await getHealth();
      setHealth(nextHealth);

      try {
        const nextReady = await getReady();
        setReady(nextReady);
      } catch (caught) {
        const degradedReady = extractReadyFromError(caught);
        if (degradedReady) {
          setReady(degradedReady);
        } else {
          setReady(null);
        }
        setStatusError(
          caught instanceof Error ? caught.message : "Readiness indisponivel.",
        );
      }
    } catch (caught) {
      setHealth(null);
      setReady(null);
      setStatusError(caught instanceof Error ? caught.message : "API indisponivel.");
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refreshStatus();
  }, [refreshStatus]);

  const handleDiagnostics = useCallback(
    (diagnostics?: RetrievalDiagnostics | null) => {
      setActiveProvider(getProviderLabel(diagnostics));
    },
    [],
  );

  const handleUploadCompleted = useCallback(
    (response: UploadJobResponse) => {
      setDocumentsCount((current) => current + 1);
      addActivity({
        label: `Envio: ${response.filename}`,
        detail: `Processamento concluído · documento ${response.document_id ?? "pendente"}`,
        category: "envio",
      });
    },
    [addActivity],
  );

  const handleDeleted = useCallback(
    (document: { file_name: string; chunks_count: number }) => {
      setDocumentsCount((current) => Math.max(0, current - 1));
      addActivity({
        label: `Remoção: ${document.file_name}`,
        detail: `${document.chunks_count} trechos removidos`,
        category: "documento",
      });
    },
    [addActivity],
  );

  const handleSearched = useCallback(
    (response: SearchResponse) => {
      addActivity({
        label: `Busca: ${response.query}`,
        detail: `${response.results.length} trechos encontrados`,
        category: "busca",
      });
    },
    [addActivity],
  );

  const handleAnswered = useCallback(
    (response: ChatResponse) => {
      addActivity({
        label: `Pergunta: ${response.question}`,
        detail: `${response.sources.length} fontes citadas`,
        category: "pergunta",
      });
    },
    [addActivity],
  );

  const page = pageCopy[currentPage];
  const apiStatus = health?.status ?? (statusError ? "offline" : "checking");
  const readyStatus = ready?.status ?? "unknown";

  const content = useMemo(() => {
    const requestOptions = {
      tenantId,
      apiToken,
    };

    switch (currentPage) {
      case "dashboard":
        return (
          <Dashboard
            health={health}
            ready={ready}
            statusError={statusError}
            documentsCount={documentsCount}
            activeProvider={activeProvider}
            tenantId={tenantId}
            activities={activities}
            isRefreshing={isRefreshing}
            onRefresh={refreshStatus}
            onNavigate={setCurrentPage}
          />
        );
      case "payables":
        return <Payables {...requestOptions} />;
      case "upload":
        return (
          <Upload
            {...requestOptions}
            onCompleted={handleUploadCompleted}
            onOpenDocuments={() => setCurrentPage("documents")}
          />
        );
      case "documents":
        return <Documents {...requestOptions} onDeleted={handleDeleted} />;
      case "search":
        return (
          <SearchPage
            {...requestOptions}
            onSearched={handleSearched}
            onDiagnostics={handleDiagnostics}
          />
        );
      case "chat":
        return (
          <Chat
            {...requestOptions}
            onAnswered={handleAnswered}
            onDiagnostics={handleDiagnostics}
          />
        );
      case "organization":
        return <OrganizationPage {...requestOptions} />;
      case "plan":
        return <PlanPage {...requestOptions} />;
      default:
        return null;
    }
  }, [
    activities,
    activeProvider,
    apiToken,
    currentPage,
    documentsCount,
    handleAnswered,
    handleDiagnostics,
    handleDeleted,
    handleSearched,
    handleUploadCompleted,
    health,
    isRefreshing,
    ready,
    refreshStatus,
    statusError,
    tenantId,
  ]);

  if (isCheckingAuth) {
    return (
      <main className="grid min-h-screen place-items-center px-4 text-center">
        <div>
          <p className="text-lg font-bold text-ink">Leia<span className="text-accent">Nota</span></p>
          <p className="mt-3 text-sm text-muted">Validando sessão...</p>
        </div>
      </main>
    );
  }

  if (!authUser || !apiToken) {
    return <LoginPage onAuthenticated={applyAuthResponse} />;
  }

  return (
    <AppShell
      currentPage={currentPage}
      pageTitle={page.title}
      pageSubtitle={page.subtitle}
      tenantId={tenantId}
      apiToken={apiToken}
      authUser={authUser}
      apiStatus={apiStatus}
      readyStatus={readyStatus}
      isRefreshing={isRefreshing}
      onNavigate={setCurrentPage}
      onTenantChange={setTenantId}
      onLogout={clearSession}
      onRefresh={refreshStatus}
    >
      {content}
    </AppShell>
  );
}
