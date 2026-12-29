import type { OrganizationInvitation } from "../../lib/types";
import { SurfaceCard } from "../ui/SurfaceCard";
import { StatusBadge } from "../ui/StatusBadge";
import {
  formatOrganizationDate,
  invitationStatusLabel,
  roleLabel,
} from "./organizationPresentation";

export function InvitationsPanel({
  invitations,
}: {
  invitations: OrganizationInvitation[];
}) {
  return (
    <SurfaceCard className="min-w-0 p-5 lg:p-6">
      <h2 className="text-lg font-bold text-ink">Convites</h2>
      <div className="mt-4 grid gap-3">
        {invitations.length ? (
          invitations.map((invitation) => (
            <div
              key={invitation.id}
              className="flex min-w-0 flex-col gap-2 rounded-md border border-line bg-surface px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <p className="break-all text-sm font-semibold text-ink">
                  {invitation.email}
                </p>
                <p className="mt-1 text-xs text-muted">
                  {formatOrganizationDate(invitation.created_at)}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge label={roleLabel(invitation.role)} />
                <StatusBadge
                  label={invitationStatusLabel(invitation.status)}
                  tone="warning"
                />
              </div>
            </div>
          ))
        ) : (
          <p className="rounded-md border border-line bg-subtle px-4 py-3 text-sm text-muted">
            Nenhum convite pendente.
          </p>
        )}
      </div>
    </SurfaceCard>
  );
}
