import { Bot, UserRound } from "lucide-react";

import type { ChatMessageItem } from "../../lib/types";
import { cn } from "../../lib/utils";

interface ChatMessageProps {
  message: ChatMessageItem;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isAssistant = message.role === "assistant";
  const Icon = isAssistant ? Bot : UserRound;

  return (
    <article
      className={cn(
        "flex gap-3",
        isAssistant ? "justify-start" : "justify-end",
      )}
    >
      {isAssistant ? (
        <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md border border-line bg-navy-soft text-navy">
          <Icon className="h-4 w-4" aria-hidden="true" />
        </div>
      ) : null}

      <div
        className={cn(
          "max-w-[760px] rounded-md border px-4 py-3 text-sm leading-6",
          isAssistant
            ? "border-line bg-surface text-ink"
            : "border-[#bfd0df] bg-navy-soft text-ink",
        )}
      >
        <p className="whitespace-pre-wrap">{message.content}</p>
      </div>

      {!isAssistant ? (
        <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md border border-[#b8d8d1] bg-selected text-accent">
          <Icon className="h-4 w-4" aria-hidden="true" />
        </div>
      ) : null}
    </article>
  );
}
