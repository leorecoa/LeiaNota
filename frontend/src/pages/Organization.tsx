import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { Save } from "lucide-react";

import {
  createOrganizationApiKey,
  exportOrganizationData,
  getCurrentOrganization,
  inviteOrganizationMember,
  listOrganizationApiKeys,
  listOrganizationInvitations,
  listOrganizationMembers,
  revokeOrganizationApiKey,
  updateCurrentOrganization,
  updateOrganizationMemberRole,
} from "../lib/api";
import type {
  Organization,
  OrganizationApiKey,
  OrganizationInvitation,
  OrganizationMember,
} from "../lib/types";
import { Button } from "../components/ui/Button";
import { ErrorState } from "../components/ui/ErrorState";
import { SurfaceCard } from "../components/ui/SurfaceCard";
import { Input } from "../components/ui/Input";
import { LoadingState } from "../components/ui/LoadingState";
import { StatusBadge } from "../components/ui/StatusBadge";
import { ApiKeysPanel } from "../components/organizacao/ApiKeysPanel";
import { InvitationsPanel } from "../components/organizacao/InvitationsPanel";
import { MembersPanel } from "../components/organizacao/MembersPanel";
import { OrganizationAccessPanel } from "../components/organizacao/OrganizationAccessPanel";
import { roleLabel } from "../components/organizacao/organizationPresentation";

interface OrganizationPageProps {
  tenantId?: string;
  apiToken?: string;
}


export function OrganizationPage({ tenantId, apiToken }: OrganizationPageProps) {
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [members, setMembers] = useState<OrganizationMember[]>([]);
  const [invitations, setInvitations] = useState<OrganizationInvitation[]>([]);
  const [apiKeys, setApiKeys] = useState<OrganizationApiKey[]>([]);
  const [name, setName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("member");
  const [apiKeyName, setApiKeyName] = useState("");
  const [apiKeyRole, setApiKeyRole] = useState("member");
  const [newApiKey, setNewApiKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  const requestOptions = useMemo(() => ({ tenantId, apiToken }), [apiToken, tenantId]);
  const canManage = organization
    ? ["owner", "admin"].includes(organization.current_user_role)
    : false;
  const canGrantAdmin = organization?.current_user_role === "owner";

  const refresh = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [nextOrganization, nextMembers, nextInvitations, nextApiKeys] = await Promise.all([
        getCurrentOrganization(requestOptions),
        listOrganizationMembers(requestOptions),
        listOrganizationInvitations(requestOptions).catch(() => ({ invitations: [] })),
        listOrganizationApiKeys(requestOptions).catch(() => ({ api_keys: [] })),
      ]);
      setOrganization(nextOrganization);
      setName(nextOrganization.name);
      setMembers(nextMembers.members);
      setInvitations(nextInvitations.invitations);
      setApiKeys(nextApiKeys.api_keys);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Organização indisponível.");
    } finally {
      setIsLoading(false);
    }
  }, [requestOptions]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await updateCurrentOrganization({ name }, requestOptions);
      setOrganization(updated);
      setName(updated.name);
      setNotice("Organização atualizada.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Não foi possível salvar.");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleInvite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSaving(true);
    setError(null);
    setNotice(null);
    try {
      const invitation = await inviteOrganizationMember(
        { email: inviteEmail, role: inviteRole },
        requestOptions,
      );
      setInvitations((current) => [invitation, ...current.filter((item) => item.id !== invitation.id)]);
      setInviteEmail("");
      setInviteRole("member");
      setNotice(`Convite criado para ${invitation.email}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Não foi possível convidar.");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleRoleChange(member: OrganizationMember, role: string) {
    setIsSaving(true);
    setError(null);
    setNotice(null);
    try {
      const response = await updateOrganizationMemberRole(
        member.user_id,
        { role },
        requestOptions,
      );
      const updated = response.members[0];
      setMembers((current) =>
        current.map((item) => (item.user_id === updated.user_id ? updated : item)),
      );
      setNotice(`Papel atualizado para ${updated.email}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Não foi possível alterar o papel.");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleCreateApiKey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSaving(true);
    setError(null);
    setNotice(null);
    setNewApiKey(null);
    try {
      const created = await createOrganizationApiKey(
        { name: apiKeyName, role: apiKeyRole },
        requestOptions,
      );
      setApiKeys((current) => [created, ...current]);
      setApiKeyName("");
      setApiKeyRole("member");
      setNewApiKey(created.api_key);
      setNotice(`Chave de integração criada: ${created.name}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Não foi possível criar a chave de integração.");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleRevokeApiKey(apiKey: OrganizationApiKey) {
    setIsSaving(true);
    setError(null);
    setNotice(null);
    try {
      const response = await revokeOrganizationApiKey(apiKey.id, requestOptions);
      const revoked = response.api_keys[0];
      setApiKeys((current) =>
        current.map((item) => (item.id === revoked.id ? revoked : item)),
      );
      setNotice(`Chave de integração revogada: ${revoked.name}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Não foi possível revogar a chave de integração.");
    } finally {
      setIsSaving(false);
    }
  }

  if (isLoading) {
    return <LoadingState label="Carregando organização" />;
  }

  const handleExport = async () => {
    try {
      const blob = await exportOrganizationData({ tenantId, apiToken });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "leianota-export.json";
      link.click();
      URL.revokeObjectURL(url);
      setNotice("Dados da organização exportados.");
    } catch (caught) {
      setError(
        caught instanceof Error ? caught.message : "Exportação falhou.",
      );
    }
  };

  return (
    <div className="grid min-w-0 gap-6">
      {error ? <ErrorState title="Organização" message={error} /> : null}
      {notice ? (
        <p className="rounded-md border border-success-line bg-success-soft px-4 py-3 text-sm font-semibold text-success">
          {notice}
        </p>
      ) : null}

      <div className="grid min-w-0 gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
        <SurfaceCard className="min-w-0 p-5 lg:p-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <h2 className="text-lg font-bold text-ink">Organização</h2>
              <p className="mt-1 break-all text-sm text-muted">{organization?.id}</p>
            </div>
            <StatusBadge
              label={roleLabel(organization?.current_user_role)}
              tone={canManage ? "success" : "neutral"}
            />
          </div>

          <form
            className="mt-5 grid gap-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end"
            onSubmit={handleSave}
          >
            <label className="field-label">
              Nome da organização
              <Input
                value={name}
                onChange={(event) => setName(event.target.value)}
                disabled={!canManage || isSaving}
                aria-label="Nome da organização"
              />
            </label>
            <Button
              type="submit"
              disabled={!canManage || isSaving}
              icon={<Save className="h-4 w-4" aria-hidden="true" />}
            >
              Salvar
            </Button>
          </form>
        </SurfaceCard>

        <OrganizationAccessPanel
          canManage={canManage}
          isSaving={isSaving}
          onRefresh={() => void refresh()}
          onExport={() => void handleExport()}
        />
      </div>

      <MembersPanel
        members={members}
        inviteEmail={inviteEmail}
        inviteRole={inviteRole}
        canManage={canManage}
        canGrantAdmin={canGrantAdmin}
        isSaving={isSaving}
        onInviteEmailChange={setInviteEmail}
        onInviteRoleChange={setInviteRole}
        onInvite={handleInvite}
        onRoleChange={(member, role) => void handleRoleChange(member, role)}
      />

      <ApiKeysPanel
        apiKeys={apiKeys}
        apiKeyName={apiKeyName}
        apiKeyRole={apiKeyRole}
        newApiKey={newApiKey}
        canManage={canManage}
        canGrantAdmin={canGrantAdmin}
        isSaving={isSaving}
        onApiKeyNameChange={setApiKeyName}
        onApiKeyRoleChange={setApiKeyRole}
        onCreate={handleCreateApiKey}
        onRevoke={(apiKey) => void handleRevokeApiKey(apiKey)}
      />

      <InvitationsPanel invitations={invitations} />
    </div>
  );
}
