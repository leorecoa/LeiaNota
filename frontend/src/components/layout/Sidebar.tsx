import {
  BarChart3,
  FileStack,
  FileUp,
  MessageSquareText,
  ReceiptText,
  Settings,
  FileCheck2,
  Search,
  CreditCard,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { cn } from "../../lib/utils";

export type PageKey =
  | "dashboard"
  | "payables"
  | "documents"
  | "upload"
  | "search"
  | "chat"
  | "organization"
  | "plan";

interface NavItem {
  key: PageKey;
  label: string;
  description: string;
  icon: LucideIcon;
}

const navItems: NavItem[] = [
  {
    key: "dashboard",
    label: "Visão geral",
    description: "Operação",
    icon: BarChart3,
  },
  {
    key: "payables",
    label: "Contas a pagar",
    description: "Conferência",
    icon: ReceiptText,
  },
  {
    key: "upload",
    label: "Enviar documento",
    description: "Notas e boletos",
    icon: FileUp,
  },
  {
    key: "documents",
    label: "Documentos",
    description: "Biblioteca",
    icon: FileStack,
  },
  {
    key: "search",
    label: "Busca",
    description: "Por conteúdo",
    icon: Search,
  },
  {
    key: "chat",
    label: "Perguntas",
    description: "Com fontes",
    icon: MessageSquareText,
  },
  {
    key: "plan",
    label: "Plano",
    description: "Assinatura e uso",
    icon: CreditCard,
  },
  {
    key: "organization",
    label: "Organização",
    description: "Equipe e acesso",
    icon: Settings,
  },
];

interface SidebarProps {
  currentPage: PageKey;
  onNavigate: (page: PageKey) => void;
}

export function Sidebar({ currentPage, onNavigate }: SidebarProps) {
  return (
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-line bg-surface px-4 py-5 lg:block">
      <div className="flex h-full flex-col">
        <div className="flex items-center gap-3 px-2">
          <div className="grid h-11 w-11 place-items-center rounded-md bg-navy text-white">
            <FileCheck2 className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <p className="text-lg font-bold leading-6 text-ink">
              Leia<span className="text-accent">Nota</span>
            </p>
            <p className="mt-0.5 text-xs font-medium text-muted">Contas a pagar</p>
          </div>
        </div>

        <nav className="mt-8 grid gap-2" aria-label="Principal">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = currentPage === item.key;

            return (
              <button
                key={item.key}
                type="button"
                onClick={() => onNavigate(item.key)}
                className={cn(
                  "group flex min-h-14 items-center gap-3 rounded-md border-l-4 px-3 text-left transition",
                  isActive
                    ? "border-accent bg-selected text-ink"
                    : "border-transparent text-secondary hover:bg-subtle hover:text-ink",
                )}
              >
                <span
                  className={cn(
                    "grid h-9 w-9 place-items-center rounded-md border transition",
                    isActive
                      ? "border-success-line bg-surface text-accent"
                      : "border-line bg-surface text-muted group-hover:text-navy",
                  )}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-bold">{item.label}</span>
                  <span className="block text-xs text-muted">{item.description}</span>
                </span>
              </button>
            );
          })}
        </nav>

        <div className="mt-auto rounded-md border border-line bg-subtle p-4">
          <p className="text-xs font-bold uppercase tracking-[0.12em] text-navy">
            Conferência humana
          </p>
          <p className="mt-2 text-sm leading-6 text-secondary">
            Nenhum valor é aprovado sem a conferência da sua equipe.
          </p>
        </div>
      </div>
    </aside>
  );
}
