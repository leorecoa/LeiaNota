import { useEffect, useRef, useState, type ReactElement } from "react";
import {
  ArrowRight,
  CheckCircle2,
  Clock3,
  FileUp,
  LoaderCircle,
  UploadCloud,
  XCircle,
} from "lucide-react";

import { getUploadJob, uploadDocument } from "../../lib/api";
import type { ApiRequestOptions, UploadJobResponse, UploadJobStatus } from "../../lib/types";
import { cn } from "../../lib/utils";
import { Button } from "../ui/Button";
import { ErrorState } from "../ui/ErrorState";
import { SurfaceCard } from "../ui/SurfaceCard";
import { Input } from "../ui/Input";
import { StatusBadge } from "../ui/StatusBadge";

const supportedTypes = ["TXT", "Markdown", "HTML", "JSON", "PDF", "DOCX"];

interface UploadPanelProps extends ApiRequestOptions {
  onCompleted: (response: UploadJobResponse) => void;
  onOpenDocuments: () => void;
}

const statusTone: Record<UploadJobStatus, "success" | "warning" | "danger" | "info" | "neutral"> = {
  pending: "warning",
  processing: "info",
  completed: "success",
  failed: "danger",
  canceled: "neutral",
};

const statusIcon: Record<UploadJobStatus, ReactElement> = {
  pending: <Clock3 className="h-5 w-5" aria-hidden="true" />,
  processing: <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden="true" />,
  completed: <CheckCircle2 className="h-5 w-5" aria-hidden="true" />,
  failed: <XCircle className="h-5 w-5" aria-hidden="true" />,
  canceled: <XCircle className="h-5 w-5" aria-hidden="true" />,
};

const statusLabel: Record<UploadJobStatus, string> = {
  pending: "Aguardando",
  processing: "Processando",
  completed: "Concluído",
  failed: "Falhou",
  canceled: "Cancelado",
};

const terminalStatuses: UploadJobStatus[] = ["completed", "failed", "canceled"];

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

export function UploadPanel({
  tenantId,
  apiToken,
  onCompleted,
  onOpenDocuments,
}: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const pollingRunRef = useRef(0);
  const [file, setFile] = useState<File | null>(null);
  const [localTenant, setLocalTenant] = useState(tenantId ?? "");
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isPolling, setIsPolling] = useState(false);
  const [uploadResult, setUploadResult] = useState<UploadJobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLocalTenant(tenantId ?? "");
  }, [tenantId]);

  useEffect(() => {
    return () => {
      pollingRunRef.current += 1;
    };
  }, []);

  const handleFile = (nextFile?: File | null) => {
    if (!nextFile) {
      return;
    }
    pollingRunRef.current += 1;
    setFile(nextFile);
    setUploadResult(null);
    setIsPolling(false);
    setError(null);
  };

  const pollUploadStatus = async (
    initialJob: UploadJobResponse,
    options: ApiRequestOptions,
  ) => {
    const runId = pollingRunRef.current + 1;
    pollingRunRef.current = runId;
    setIsPolling(!terminalStatuses.includes(initialJob.status));

    let latestJob = initialJob;
    for (let attempt = 0; attempt < 60; attempt += 1) {
      if (pollingRunRef.current !== runId) {
        return;
      }

      if (latestJob.status === "completed") {
        setIsPolling(false);
        onCompleted(latestJob);
        return;
      }

      if (latestJob.status === "failed") {
        setIsPolling(false);
        setError(latestJob.error_message || "Falha ao processar o documento.");
        return;
      }

      if (latestJob.status === "canceled") {
        setIsPolling(false);
        return;
      }

      await wait(attempt === 0 ? 800 : 1500);

      try {
        latestJob = await getUploadJob(initialJob.job_id, options);
        setUploadResult(latestJob);
      } catch (caught) {
        if (pollingRunRef.current !== runId) {
          return;
        }
        setIsPolling(false);
        setError(caught instanceof Error ? caught.message : "Falha ao consultar status.");
        return;
      }
    }

    if (pollingRunRef.current === runId) {
      setIsPolling(false);
      setError("Tempo limite ao aguardar o processamento do envio.");
    }
  };

  const handleSubmit = async () => {
    if (!file) {
      setError("Selecione um arquivo.");
      return;
    }

    setIsUploading(true);
    setUploadResult(null);
    setError(null);
    try {
      const requestOptions = {
        tenantId: localTenant || tenantId,
        apiToken,
      };
      const response = await uploadDocument(file, {
        ...requestOptions,
      });
      setUploadResult(response);
      void pollUploadStatus(response, requestOptions);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Falha ao enviar arquivo.");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <SurfaceCard className="p-5 lg:p-6" elevated>
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h2 className="text-lg font-bold text-ink">Enviar documento</h2>
          <p className="mt-1 text-sm text-muted">TXT, Markdown, HTML, JSON, PDF e DOCX</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {supportedTypes.map((type) => (
            <StatusBadge key={type} label={type} tone="info" />
          ))}
        </div>
      </div>

      <div className="mt-6 grid gap-5 xl:grid-cols-[1.4fr_0.6fr]">
        <div
          onDragOver={(event) => {
            event.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setIsDragging(false);
            handleFile(event.dataTransfer.files.item(0));
          }}
          className={cn(
            "grid min-h-72 place-items-center rounded-md border border-dashed p-8 text-center transition",
            isDragging
              ? "border-accent bg-selected"
              : "border-line-strong bg-subtle hover:border-accent hover:bg-selected",
          )}
        >
          <input
            ref={inputRef}
            type="file"
            className="sr-only"
            accept=".txt,.md,.html,.htm,.json,.pdf,.docx,text/plain,text/markdown,text/html,application/xhtml+xml,application/json,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(event) => handleFile(event.target.files?.item(0))}
            aria-label="Selecionar arquivo"
          />
          <div className="grid justify-items-center gap-4">
            <div className="grid h-14 w-14 place-items-center rounded-md border-line bg-navy-soft text-navy">
              <UploadCloud className="h-7 w-7" aria-hidden="true" />
            </div>
            <div>
              <p className="text-base font-bold text-ink">
                {file ? file.name : "Arraste o documento"}
              </p>
              <p className="mt-1 text-sm text-muted">
                {file ? `${Math.ceil(file.size / 1024)} KB` : "Selecione um arquivo local"}
              </p>
            </div>
            <Button
              variant="secondary"
              onClick={() => inputRef.current?.click()}
              icon={<FileUp className="h-4 w-4" aria-hidden="true" />}
            >
              Selecionar arquivo
            </Button>
          </div>
        </div>

        <div className="grid content-start gap-4">
          <label className="field-label">
            Identificador da organização (opcional)
            <Input
              value={localTenant}
              onChange={(event) => setLocalTenant(event.target.value)}
              placeholder="empresa-exemplo"
              aria-label="Organização do envio"
            />
          </label>

          <Button
            onClick={handleSubmit}
            disabled={isUploading || isPolling}
            icon={
              isUploading ? (
                <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <FileUp className="h-4 w-4" aria-hidden="true" />
              )
            }
          >
            {isUploading ? "Enviando" : "Enviar documento"}
          </Button>

          {error ? <ErrorState message={error} /> : null}

          {uploadResult ? (
            <div className="rounded-md border border-line bg-surface p-4">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2 text-ink">
                  <span className={cn(
                    "grid h-8 w-8 place-items-center rounded-md border",
                    uploadResult.status === "completed"
                      ? "border-success-line bg-success-soft text-success"
                      : uploadResult.status === "failed"
                        ? "border-danger-line bg-danger-soft text-danger"
                        : "border-[#bfd0df] bg-navy-soft text-navy",
                  )}>
                    {statusIcon[uploadResult.status]}
                  </span>
                  <div>
                    <p className="text-sm font-bold">
                      {uploadResult.status === "completed"
                        ? "Envio concluído"
                        : uploadResult.status === "failed"
                          ? "Envio falhou"
                          : uploadResult.status === "canceled"
                            ? "Envio cancelado"
                            : "Envio em processamento"}
                    </p>
                    <p className="text-xs text-muted">{uploadResult.message}</p>
                  </div>
                </div>
                <StatusBadge
                  label={statusLabel[uploadResult.status]}
                  tone={statusTone[uploadResult.status]}
                />
              </div>
              <dl className="mt-4 grid gap-2 text-sm">
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Arquivo</dt>
                  <dd className="truncate text-secondary">{uploadResult.filename}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Tamanho</dt>
                  <dd className="font-bold text-ink">
                    {Math.ceil(uploadResult.file_size / 1024)} KB
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Processamento</dt>
                  <dd className="max-w-40 truncate font-mono text-xs text-secondary">
                    {uploadResult.job_id}
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Tentativas</dt>
                  <dd className="font-bold text-ink">
                    {uploadResult.attempts}/{uploadResult.max_attempts}
                  </dd>
                </div>
                {uploadResult.document_id ? (
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted">Documento</dt>
                    <dd className="max-w-40 truncate font-mono text-xs text-success">
                      {uploadResult.document_id}
                    </dd>
                  </div>
                ) : null}
              </dl>
              {uploadResult.status === "failed" && uploadResult.last_error ? (
                <p className="mt-4 rounded-md border border-danger-line bg-danger-soft p-3 text-xs font-semibold text-danger">
                  {uploadResult.last_error}
                </p>
              ) : null}
              {uploadResult.status === "completed" ? (
                <Button
                  className="mt-4 w-full"
                  variant="secondary"
                  onClick={onOpenDocuments}
                  icon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
                >
                  Abrir Documentos
                </Button>
              ) : null}
            </div>
          ) : null}
        </div>
      </div>
    </SurfaceCard>
  );
}
