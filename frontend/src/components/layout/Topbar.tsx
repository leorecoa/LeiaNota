import { LogOut, RefreshCw } from "lucide-react";

import type { AuthUser } from "../../lib/types";
import { Button } from "../ui/Button";
import { StatusBadge } from "../ui/StatusBadge";

interface TopbarProps {
  pageTitle: string;
  pageSubtitle: string;
  tenantId: string;
  apiToken: string;
  authUser: AuthUser;
  apiStatus: string;
  readyStatus: string;
  isRefreshing: boolean;
  onTenantChange: (value: string) => void;
  onLogout: () => void;
  onRefresh: () => void;
}

function statusLabel(value: string): string {
  if (value === "healthy") return "Operacional";
  if (value === "ready") return "Pronto";
  if (value === "offline" || value === "unavailable" || value === "error") return "Indisponível";
  if (value === "not_ready") return "Atenção";
  if (value === "checking") return "Verificando";
  return "Verificando";
}

function statusTone(value: string): "success" | "danger" | "neutral" | "warning" {
  if (value === "healthy" || value === "ready") {
    return "success";
  }
  if (value === "offline" || value === "unavailable" || value === "error") {
    return "danger";
  }
  if (value === "not_ready") {
    return "warning";
  }
  return "neutral";
}

const ROLE_LABELS: Record<string, string> = {
  owner: "Proprietário",
  admin: "Administrador",
  member: "Membro",
  viewer: "Leitor",
};

function roleLabel(role?: string): string {
  return role ? (ROLE_LABELS[role] ?? role) : "Membro";
}

export function Topbar({
  pageTitle,
  pageSubtitle,
  tenantId,
  authUser,
  apiStatus,
  readyStatus,
  isRefreshing,
  onTenantChange,
  onLogout,
  onRefresh,
}: TopbarProps) {
  const currentMembership = authUser.organizations.find(
    (membership) => membership.organization_id === tenantId,
  );
  const userLabel = authUser.full_name?.trim() || authUser.email;

  return (
    <header className="border-b border-line bg-surface px-4 py-4 lg:sticky lg:top-0 lg:z-20 lg:px-8">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-bold text-ink sm:text-2xl">{pageTitle}</h1>
            <StatusBadge label={statusLabel(apiStatus)} tone={statusTone(apiStatus)} />
            {!(apiStatus === "healthy" && readyStatus === "ready") ? (
              <StatusBadge label={statusLabel(readyStatus)} tone={statusTone(readyStatus)} />
            ) : null}
          </div>
          <p className="mt-1 hidden text-sm text-muted sm:block">{pageSubtitle}</p>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-[minmax(160px,200px)_minmax(180px,220px)_auto_auto] sm:items-end">
          <div className="min-w-0">
            <p className="text-xs font-bold uppercase tracking-[0.12em] text-muted">
              Sessão
            </p>
            <p className="mt-1 truncate text-sm font-semibold text-ink">{userLabel}</p>
            <p className="mt-0.5 text-xs text-muted">
              {roleLabel(currentMembership?.role)} · sessão ativa
            </p>
          </div>
          <label className="field-label">
            Organização
            <select
              className="input-surface"
              value={tenantId}
              onChange={(event) => onTenantChange(event.target.value)}
              aria-label="Organização atual"
            >
              {authUser.organizations.map((membership) => (
                <option key={membership.organization_id} value={membership.organization_id}>
                  {membership.organization_id} · {roleLabel(membership.role)}
                </option>
              ))}
            </select>
          </label>
          <Button
            variant="secondary"
            onClick={onRefresh}
            disabled={isRefreshing}
            icon={<RefreshCw className={isRefreshing ? "h-4 w-4 animate-spin" : "h-4 w-4"} />}
          >
            Atualizar
          </Button>
          <Button
            variant="ghost"
            onClick={onLogout}
            icon={<LogOut className="h-4 w-4" />}
          >
            Sair
          </Button>
        </div>
      </div>
    </header>
  );
}
