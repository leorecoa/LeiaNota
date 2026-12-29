import { FormEvent, useState } from "react";
import { FileCheck2, LogIn, UserPlus } from "lucide-react";

import { ApiError, login, register } from "../lib/api";
import type { AuthTokenResponse } from "../lib/types";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";

interface LoginPageProps {
  onAuthenticated: (response: AuthTokenResponse) => void;
}

type AuthMode = "login" | "register";

function errorMessage(error: unknown): string {
  if (error instanceof ApiError || error instanceof Error) {
    return error.message;
  }
  return "Não foi possível autenticar.";
}

export function LoginPage({ onAuthenticated }: LoginPageProps) {
  const [mode, setMode] = useState<AuthMode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [organizationId, setOrganizationId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const isRegister = mode === "register";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const response = isRegister
        ? await register({
            email,
            password,
            full_name: fullName.trim() || null,
            organization_name: organizationName,
          })
        : await login({
            email,
            password,
            organization_id: organizationId.trim() || null,
          });
      onAuthenticated(response);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="grid min-h-screen place-items-center px-4 py-8">
      <section className="surface-card w-full max-w-md p-6 sm:p-8">
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 shrink-0 place-items-center rounded-md bg-navy text-white">
            <FileCheck2 className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <p className="text-xl font-bold leading-6 text-ink">
              Leia<span className="text-accent">Nota</span>
            </p>
            <p className="mt-0.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Contas a pagar
            </p>
          </div>
        </div>

        <h1 className="mt-7 text-2xl font-bold text-ink">
          {isRegister ? "Criar organização" : "Entrar"}
        </h1>
        <p className="mt-2 text-sm leading-6 text-muted">
          {isRegister
            ? "Crie a conta da sua organização para conferir notas e boletos."
            : "Acesse a conferência de notas e boletos da sua organização."}
        </p>

        <div className="mt-6 grid grid-cols-2 gap-1 rounded-md border border-line bg-subtle p-1">
          <button
            type="button"
            onClick={() => setMode("login")}
            className={`min-h-11 rounded-md text-sm font-semibold transition ${
              mode === "login"
                ? "bg-surface text-ink shadow-card"
                : "text-secondary hover:text-ink"
            }`}
          >
            Já tenho conta
          </button>
          <button
            type="button"
            onClick={() => setMode("register")}
            className={`min-h-11 rounded-md text-sm font-semibold transition ${
              mode === "register"
                ? "bg-surface text-ink shadow-card"
                : "text-secondary hover:text-ink"
            }`}
          >
            Criar conta
          </button>
        </div>

        <form className="mt-6 grid gap-4" onSubmit={handleSubmit}>
          <label className="field-label">
            E-mail
            <Input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
              aria-label="E-mail"
            />
          </label>

          <label className="field-label">
            Senha
            <Input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={8}
              required
              aria-label="Senha"
            />
          </label>

          {isRegister ? (
            <>
              <label className="field-label">
                Nome
                <Input
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  autoComplete="name"
                  aria-label="Nome"
                />
              </label>
              <label className="field-label">
                Organização
                <Input
                  value={organizationName}
                  onChange={(event) => setOrganizationName(event.target.value)}
                  required
                  aria-label="Organização"
                />
              </label>
            </>
          ) : (
            <label className="field-label">
              Organização opcional
              <Input
                value={organizationId}
                onChange={(event) => setOrganizationId(event.target.value)}
                placeholder="Identificador, quando necessário"
                aria-label="Organização opcional"
              />
            </label>
          )}

          {error ? (
            <p className="rounded-md border border-danger-line bg-danger-soft px-3 py-2 text-sm font-semibold text-danger">
              {error}
            </p>
          ) : null}

          <Button type="submit" disabled={isSubmitting} icon={isRegister ? <UserPlus className="h-4 w-4" /> : <LogIn className="h-4 w-4" />}>
            {isSubmitting ? "Aguarde..." : isRegister ? "Criar conta" : "Entrar"}
          </Button>
        </form>
        <footer className="mt-6 flex flex-wrap justify-center gap-x-4 gap-y-1 border-t border-line pt-4 text-sm font-semibold text-navy">
          <a href="/termos" className="min-h-11 py-2">Termos de uso</a>
          <a href="/privacidade" className="min-h-11 py-2">Privacidade</a>
          <a href="/suporte" className="min-h-11 py-2">Suporte</a>
        </footer>
      </section>
    </main>
  );
}
