import { Building2, Download, RefreshCw } from "lucide-react";

import { Button } from "../ui/Button";
import { SurfaceCard } from "../ui/SurfaceCard";

interface OrganizationAccessPanelProps {
  canManage: boolean;
  isSaving: boolean;
  onRefresh: () => void;
  onExport: () => void;
}

export function OrganizationAccessPanel({
  canManage,
  isSaving,
  onRefresh,
  onExport,
}: OrganizationAccessPanelProps) {
  return (
    <SurfaceCard className="min-w-0 p-5 lg:p-6">
      <div className="flex items-center gap-3">
        <div className="grid h-10 w-10 shrink-0 place-items-center rounded-md border border-line bg-navy-soft text-navy">
          <Building2 className="h-5 w-5" aria-hidden="true" />
        </div>
        <div>
          <h2 className="text-lg font-bold text-ink">Controle de acesso</h2>
          <p className="mt-1 text-sm text-muted">
            Proprietário, administrador, membro e leitor
          </p>
        </div>
      </div>
      <Button
        className="mt-5 w-full"
        variant="secondary"
        onClick={onRefresh}
        disabled={isSaving}
        icon={<RefreshCw className="h-4 w-4" aria-hidden="true" />}
      >
        Atualizar
      </Button>
      <Button
        className="mt-3 w-full"
        variant="secondary"
        onClick={onExport}
        disabled={!canManage || isSaving}
        icon={<Download className="h-4 w-4" aria-hidden="true" />}
      >
        Exportar dados da organização
      </Button>
      <p className="mt-2 text-xs leading-5 text-muted">
        Cópia em JSON: organização, membros, documentos, contas a pagar e
        auditoria. Sem senhas nem chaves.
      </p>
    </SurfaceCard>
  );
}
