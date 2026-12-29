import type { FormEvent } from "react";

import type { OrganizationApiKey } from "../../lib/types";
import { Button } from "../ui/Button";
import { SurfaceCard } from "../ui/SurfaceCard";
import { Input } from "../ui/Input";
import { StatusBadge } from "../ui/StatusBadge";
import { roleLabel, roleOptions } from "./organizationPresentation";

interface ApiKeysPanelProps {
  apiKeys: OrganizationApiKey[];
  apiKeyName: string;
  apiKeyRole: string;
  newApiKey: string | null;
  canManage: boolean;
  canGrantAdmin: boolean;
  isSaving: boolean;
  onApiKeyNameChange: (value: string) => void;
  onApiKeyRoleChange: (value: string) => void;
  onCreate: (event: FormEvent<HTMLFormElement>) => void;
  onRevoke: (apiKey: OrganizationApiKey) => void;
}

export function ApiKeysPanel({
  apiKeys,
  apiKeyName,
  apiKeyRole,
  newApiKey,
  canManage,
  canGrantAdmin,
  isSaving,
  onApiKeyNameChange,
  onApiKeyRoleChange,
  onCreate,
  onRevoke,
}: ApiKeysPanelProps) {
  const availableRoles = roleOptions.filter(
    (role) => canGrantAdmin || role !== "admin",
  );

  return (
    <SurfaceCard className="min-w-0 p-5 lg:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h2 className="text-lg font-bold text-ink">Chaves de integração</h2>
          <p className="mt-1 text-sm text-muted">
            Credenciais restritas a esta organização
          </p>
        </div>
        <form
          className="grid min-w-0 gap-3 sm:grid-cols-[minmax(220px,1fr)_160px_auto]"
          onSubmit={onCreate}
        >
          <label className="field-label">
            Nome da chave
            <Input
              value={apiKeyName}
              onChange={(event) => onApiKeyNameChange(event.target.value)}
              disabled={!canManage || isSaving}
              required
              aria-label="Nome da chave de integração"
            />
          </label>
          <label className="field-label">
            Papel
            <select
              className="input-surface"
              value={apiKeyRole}
              onChange={(event) => onApiKeyRoleChange(event.target.value)}
              disabled={!canManage || isSaving}
              aria-label="Papel da chave de integração"
            >
              {availableRoles.map((role) => (
                <option key={role} value={role}>
                  {roleLabel(role)}
                </option>
              ))}
            </select>
          </label>
          <Button type="submit" disabled={!canManage || isSaving}>
            Criar chave
          </Button>
        </form>
      </div>

      {newApiKey ? (
        <div className="mt-5 rounded-md border border-[#bfd0df] bg-navy-soft p-4">
          <p className="text-xs font-bold uppercase tracking-[0.12em] text-navy">
            Copie agora
          </p>
          <p className="mt-2 break-all font-mono text-sm text-ink">{newApiKey}</p>
        </div>
      ) : null}

      <div className="mt-5 grid gap-3">
        {apiKeys.length ? (
          apiKeys.map((apiKey) => (
            <div
              key={apiKey.id}
              className="flex min-w-0 flex-col gap-3 rounded-md border border-line bg-surface px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-ink">{apiKey.name}</p>
                <p className="mt-1 text-xs text-muted">
                  Início da chave: {apiKey.key_prefix}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge label={roleLabel(apiKey.role)} />
                <StatusBadge
                  label={apiKey.revoked_at ? "Revogada" : "Ativa"}
                  tone={apiKey.revoked_at ? "danger" : "success"}
                />
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => onRevoke(apiKey)}
                  disabled={!canManage || isSaving || Boolean(apiKey.revoked_at)}
                >
                  Revogar
                </Button>
              </div>
            </div>
          ))
        ) : (
          <p className="rounded-md border border-line bg-subtle px-4 py-3 text-sm text-muted">
            Nenhuma chave de integração criada.
          </p>
        )}
      </div>
    </SurfaceCard>
  );
}
