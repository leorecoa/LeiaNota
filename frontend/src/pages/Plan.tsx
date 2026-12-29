import { useCallback, useEffect, useMemo, useState } from "react";
import { CreditCard, FileStack, Users } from "lucide-react";

import { getCurrentPlan } from "../lib/api";
import type { CurrentPlan, PlanStatus } from "../lib/types";
import { Button } from "../components/ui/Button";
import { ErrorState } from "../components/ui/ErrorState";
import { LoadingState } from "../components/ui/LoadingState";
import { StatusBadge } from "../components/ui/StatusBadge";
import { SurfaceCard } from "../components/ui/SurfaceCard";

interface PlanPageProps {
  tenantId?: string;
  apiToken?: string;
}

const statusCopy: Record<
  PlanStatus,
  { label: string; tone: "success" | "warning" | "danger" | "neutral" | "info"; notice: string }
> = {
  trial: {
    label: "Período de teste",
    tone: "info",
    notice: "Você está no período de teste. Nenhuma cobrança foi criada.",
  },
  active: {
    label: "Ativo",
    tone: "success",
    notice: "Assinatura ativa.",
  },
  grace: {
    label: "Pagamento pendente",
    tone: "warning",
    notice: "Há um pagamento pendente. Regularize para não perder o acesso de escrita.",
  },
  blocked: {
    label: "Bloqueado",
    tone: "danger",
    notice: "O acesso de escrita está bloqueado. Leitura e exportação continuam disponíveis.",
  },
  canceled: {
    label: "Cancelado",
    tone: "neutral",
    notice: "Assinatura cancelada. Seus dados continuam disponíveis para leitura e exportação.",
  },
  sem_plano: {
    label: "Sem plano",
    tone: "neutral",
    notice: "Esta organização ainda não tem um plano registrado.",
  },
};

function formatPrice(cents: number): string {
  return (cents / 100).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

function formatDate(value: string | null): string | null {
  if (!value) return null;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return null;
  return date.toLocaleDateString("pt-BR");
}

function UsageBar({ used, limit, label }: { used: number; limit: number; label: string }) {
  const percent = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 0;
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <p className="text-sm font-semibold text-ink">{label}</p>
        <p className="text-sm tabular-nums text-secondary">
          {used} de {limit}
        </p>
      </div>
      <div
        className="mt-2 h-2 overflow-hidden rounded-full bg-subtle"
        role="progressbar"
        aria-valuenow={used}
        aria-valuemin={0}
        aria-valuemax={limit}
        aria-label={label}
      >
        <div className="h-full rounded-full bg-accent" style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

export function PlanPage({ tenantId, apiToken }: PlanPageProps) {
  const [plan, setPlan] = useState<CurrentPlan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const requestOptions = useMemo(() => ({ tenantId, apiToken }), [apiToken, tenantId]);

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      setPlan(await getCurrentPlan(requestOptions));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Não foi possível carregar o plano.");
    } finally {
      setIsLoading(false);
    }
  }, [requestOptions]);

  useEffect(() => {
    void load();
  }, [load]);

  if (isLoading) {
    return <LoadingState label="Carregando plano..." />;
  }

  if (error || !plan) {
    return (
      <div className="grid gap-4">
        <ErrorState
          title="Não foi possível carregar o plano"
          message={error ?? "Tente novamente em instantes."}
        />
        <div>
          <Button type="button" onClick={() => void load()}>
            Tentar de novo
          </Button>
        </div>
      </div>
    );
  }

  const copy = statusCopy[plan.status] ?? statusCopy.sem_plano;
  const trialEnd = formatDate(plan.trial_ends_at);
  const periodEnd = formatDate(plan.current_period_end);
  const lockedUntil = formatDate(plan.price_locked_until);

  return (
    <div className="grid gap-5">
      <SurfaceCard className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="grid h-11 w-11 place-items-center rounded-md bg-navy text-white">
              <CreditCard className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <p className="text-lg font-bold text-ink">
                {plan.plan ? `Plano ${plan.plan.name}` : "Sem plano registrado"}
              </p>
              {plan.plan ? (
                <p className="text-sm tabular-nums text-secondary">
                  {formatPrice(plan.plan.monthly_price_cents)} por mês
                </p>
              ) : null}
            </div>
          </div>
          <StatusBadge label={copy.label} tone={copy.tone} />
        </div>
        <p className="mt-4 text-sm leading-6 text-secondary">{copy.notice}</p>
        <dl className="mt-4 grid gap-2 text-sm text-secondary sm:grid-cols-3">
          {plan.status === "trial" && trialEnd ? (
            <div>
              <dt className="font-semibold text-ink">Teste até</dt>
              <dd className="tabular-nums">{trialEnd}</dd>
            </div>
          ) : null}
          {periodEnd ? (
            <div>
              <dt className="font-semibold text-ink">Período atual até</dt>
              <dd className="tabular-nums">{periodEnd}</dd>
            </div>
          ) : null}
          {lockedUntil ? (
            <div>
              <dt className="font-semibold text-ink">Preço travado até</dt>
              <dd className="tabular-nums">{lockedUntil}</dd>
            </div>
          ) : null}
        </dl>
      </SurfaceCard>

      {plan.plan ? (
        <SurfaceCard className="grid gap-5 p-5">
          <div className="flex items-center gap-2">
            <FileStack className="h-5 w-5 text-accent" aria-hidden="true" />
            <h2 className="text-base font-bold text-ink">Uso do mês</h2>
          </div>
          <UsageBar
            used={plan.documents_processed}
            limit={plan.plan.document_limit}
            label="Documentos processados"
          />
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-accent" aria-hidden="true" />
            <h2 className="text-base font-bold text-ink">Equipe</h2>
          </div>
          <UsageBar used={plan.active_users} limit={plan.plan.user_limit} label="Usuários" />
        </SurfaceCard>
      ) : null}
    </div>
  );
}
