import {
  Cpu,
  Database,
  FileStack,
  HardDrive,
  MessageSquareText,
  RefreshCw,
  Server,
  UploadCloud,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import type { ActivityItem, HealthResponse, ReadyResponse } from "../lib/types";
import { cn } from "../lib/utils";
import type { PageKey } from "../components/layout/Sidebar";
import { Button } from "../components/ui/Button";
import { ErrorState } from "../components/ui/ErrorState";
import { SurfaceCard } from "../components/ui/SurfaceCard";
import { StatusBadge } from "../components/ui/StatusBadge";

interface DashboardProps {
  health: HealthResponse | null;
  ready: ReadyResponse | null;
  statusError: string | null;
  documentsCount: number;
  activeProvider: string;
  tenantId: string;
  activities: ActivityItem[];
  isRefreshing: boolean;
  onRefresh: () => void;
  onNavigate: (page: PageKey) => void;
}

interface MetricCardProps {
  label: string;
  value: string;
  detail: string;
  icon: LucideIcon;
  tone: "success" | "info" | "neutral";
}

const toneClasses: Record<MetricCardProps["tone"], string> = {
  success: "border-success-line bg-success-soft text-success",
  info: "border-[#bfd0df] bg-navy-soft text-navy",
  neutral: "border-line bg-subtle text-secondary",
};

const activityLabels = {
  envio: "Envio",
  documento: "Documento",
  busca: "Busca",
  pergunta: "Pergunta",
} as const;

function statusLabel(value: string): string {
  const labels: Record<string, string> = {
    healthy: "Operacional",
    ready: "Pronto",
    available: "Disponível",
    unknown: "Não verificado",
    offline: "Indisponível",
    unavailable: "Indisponível",
  };
  return labels[value] ?? value;
}

function MetricCard({ label, value, detail, icon: Icon, tone }: MetricCardProps) {
  return (
    <SurfaceCard className="p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted">
            {label}
          </p>
          <p className="mt-3 break-words text-2xl font-bold leading-tight tracking-tight text-ink">{value}</p>
          <p className="mt-1 text-sm text-muted">{detail}</p>
        </div>
        <div className={cn("grid h-11 w-11 place-items-center rounded-md border", toneClasses[tone])}>
          <Icon className="h-5 w-5" aria-hidden="true" />
        </div>
      </div>
    </SurfaceCard>
  );
}

export function Dashboard({
  health,
  ready,
  statusError,
  documentsCount,
  activeProvider,
  tenantId,
  activities,
  isRefreshing,
  onRefresh,
  onNavigate,
}: DashboardProps) {
  const apiValue = health?.status ?? "offline";
  const readyValue = ready?.status ?? "unknown";
  const storageValue = ready?.storage ?? "unknown";

  const visibleActivities = activities.slice(0, 5);

  return (
    <div className="grid gap-6">
      {statusError ? <ErrorState title="Status do sistema" message={statusError} /> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <MetricCard
          label="Sistema"
          value={statusLabel(apiValue)}
          detail={health ? `Ambiente ${health.env === "production" ? "de produção" : health.env} · versão ${health.version}` : "Verificação pendente"}
          icon={Server}
          tone={apiValue === "healthy" ? "success" : "neutral"}
        />
        <MetricCard
          label="Prontidão"
          value={statusLabel(readyValue)}
          detail={ready ? `Banco de dados ${statusLabel(ready.database).toLowerCase()}` : "Dependências não verificadas"}
          icon={Database}
          tone={readyValue === "ready" ? "success" : "info"}
        />
        <MetricCard
          label="Documentos"
          value={String(documentsCount)}
          detail="Nesta sessão"
          icon={FileStack}
          tone="info"
        />
        <MetricCard
          label="Processamento"
          value={activeProvider}
          detail="Busca e respostas"
          icon={Cpu}
          tone="info"
        />
        <MetricCard
          label="Arquivos"
          value={statusLabel(storageValue)}
          detail="Armazenamento de documentos"
          icon={HardDrive}
          tone={storageValue === "available" ? "success" : "neutral"}
        />
        <MetricCard
          label="Organização"
          value={tenantId || "Não selecionada"}
          detail="Organização selecionada"
          icon={Users}
          tone="info"
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_360px]">
        <SurfaceCard className="p-5 lg:p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-lg font-bold text-ink">Atividade recente</h2>
              <p className="mt-1 text-sm text-muted">Envios, buscas e perguntas desta sessão</p>
            </div>
            <Button
              variant="secondary"
              onClick={onRefresh}
              disabled={isRefreshing}
              icon={<RefreshCw className={isRefreshing ? "h-4 w-4 animate-spin" : "h-4 w-4"} />}
            >
              Atualizar
            </Button>
          </div>

          <div className="mt-5 grid gap-3">
            {visibleActivities.length ? (
              visibleActivities.map((activity) => (
                <div
                  key={activity.id}
                  className="flex items-center justify-between gap-4 rounded-md border border-line bg-surface px-4 py-3"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-ink">{activity.label}</p>
                    <p className="mt-1 truncate text-xs text-muted">{activity.detail}</p>
                  </div>
                  <StatusBadge
                    label={activityLabels[activity.category]}
                    tone={activity.category === "envio" ? "success" : "info"}
                  />
                </div>
              ))
            ) : (
              <div className="rounded-md border border-dashed border-line-strong bg-subtle px-4 py-5">
                <p className="text-sm font-semibold text-ink">Nenhuma atividade nesta sessão</p>
                <p className="mt-1 text-sm leading-6 text-muted">Envios, buscas e perguntas aparecem aqui depois que forem realizados.</p>
              </div>
            )}
          </div>
        </SurfaceCard>

        <SurfaceCard className="grid content-between gap-6 p-5 lg:p-6" elevated>
          <div>
            <h2 className="text-lg font-bold text-ink">Área de trabalho</h2>
            <p className="mt-2 text-sm leading-6 text-muted">
              Documentos da organização e respostas com fontes citadas.
            </p>
          </div>
          <div className="grid gap-3">
            <Button
              onClick={() => onNavigate("upload")}
              icon={<UploadCloud className="h-4 w-4" aria-hidden="true" />}
            >
              Enviar documento
            </Button>
            <Button
              variant="secondary"
              onClick={() => onNavigate("chat")}
              icon={<MessageSquareText className="h-4 w-4" aria-hidden="true" />}
            >
              Fazer pergunta
            </Button>
          </div>
        </SurfaceCard>
      </div>
    </div>
  );
}
