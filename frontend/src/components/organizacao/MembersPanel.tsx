import type { FormEvent } from "react";
import { MailPlus } from "lucide-react";

import type { OrganizationMember } from "../../lib/types";
import { Button } from "../ui/Button";
import { SurfaceCard } from "../ui/SurfaceCard";
import { Input } from "../ui/Input";
import { StatusBadge } from "../ui/StatusBadge";
import {
  formatOrganizationDate,
  roleLabel,
  roleOptions,
} from "./organizationPresentation";

interface MembersPanelProps {
  members: OrganizationMember[];
  inviteEmail: string;
  inviteRole: string;
  canManage: boolean;
  canGrantAdmin: boolean;
  isSaving: boolean;
  onInviteEmailChange: (value: string) => void;
  onInviteRoleChange: (value: string) => void;
  onInvite: (event: FormEvent<HTMLFormElement>) => void;
  onRoleChange: (member: OrganizationMember, role: string) => void;
}

export function MembersPanel({
  members,
  inviteEmail,
  inviteRole,
  canManage,
  canGrantAdmin,
  isSaving,
  onInviteEmailChange,
  onInviteRoleChange,
  onInvite,
  onRoleChange,
}: MembersPanelProps) {
  const availableRoles = roleOptions.filter(
    (role) => canGrantAdmin || role !== "admin",
  );

  return (
    <SurfaceCard className="min-w-0 p-5 lg:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h2 className="text-lg font-bold text-ink">Membros</h2>
          <p className="mt-1 text-sm text-muted">
            Pessoas com acesso à organização atual
          </p>
        </div>
        <form
          className="grid min-w-0 gap-3 sm:grid-cols-[minmax(220px,1fr)_160px_auto]"
          onSubmit={onInvite}
        >
          <label className="field-label">
            E-mail do convite
            <Input
              type="email"
              value={inviteEmail}
              onChange={(event) => onInviteEmailChange(event.target.value)}
              disabled={!canManage || isSaving}
              required
              aria-label="E-mail do convite"
            />
          </label>
          <label className="field-label">
            Papel
            <select
              className="input-surface"
              value={inviteRole}
              onChange={(event) => onInviteRoleChange(event.target.value)}
              disabled={!canManage || isSaving}
              aria-label="Papel do convite"
            >
              {availableRoles.map((role) => (
                <option key={role} value={role}>
                  {roleLabel(role)}
                </option>
              ))}
            </select>
          </label>
          <Button
            type="submit"
            disabled={!canManage || isSaving}
            icon={<MailPlus className="h-4 w-4" aria-hidden="true" />}
          >
            Convidar
          </Button>
        </form>
      </div>

      <div className="mt-5 grid gap-3">
        <div className="hidden grid-cols-[minmax(0,1fr)_180px_150px] gap-4 px-4 text-xs font-bold uppercase tracking-[0.12em] text-muted sm:grid">
          <span>Usuário</span>
          <span>Papel</span>
          <span>Criado em</span>
        </div>
        {members.map((member) => (
          <div
            key={member.user_id}
            className="grid min-w-0 gap-3 rounded-md bg-subtle p-4 sm:grid-cols-[minmax(0,1fr)_180px_150px] sm:items-center sm:gap-4"
          >
            <div className="min-w-0">
              <p className="font-semibold text-ink">
                {member.full_name || member.email}
              </p>
              <p className="mt-1 break-all text-xs text-muted">{member.email}</p>
            </div>
            <div>
              {member.role === "owner" ? (
                <StatusBadge label="Proprietário" tone="success" />
              ) : (
                <select
                  className="input-surface w-full max-w-44"
                  value={member.role}
                  onChange={(event) => onRoleChange(member, event.target.value)}
                  disabled={!canManage || isSaving}
                  aria-label={`Papel de ${member.email}`}
                >
                  {availableRoles.map((role) => (
                    <option key={role} value={role}>
                      {roleLabel(role)}
                    </option>
                  ))}
                </select>
              )}
            </div>
            <p className="text-xs text-muted">
              <span className="sm:hidden">Criado em </span>
              {formatOrganizationDate(member.created_at)}
            </p>
          </div>
        ))}
      </div>
    </SurfaceCard>
  );
}
