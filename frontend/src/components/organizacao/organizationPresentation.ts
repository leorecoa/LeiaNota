export const roleOptions = ["admin", "member", "viewer"];

const ROLE_LABELS: Record<string, string> = {
  owner: "Proprietário",
  admin: "Administrador",
  member: "Membro",
  viewer: "Leitor",
};

export function roleLabel(role?: string | null): string {
  return role ? (ROLE_LABELS[role] ?? role) : "Membro";
}

export function invitationStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    pending: "Pendente",
    accepted: "Aceito",
    expired: "Expirado",
    revoked: "Revogado",
  };
  return labels[status] ?? status;
}

export function formatOrganizationDate(value?: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(date);
}
