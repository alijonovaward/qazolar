"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { useTelegramLink } from "@/hooks/useMe";
import { ApiError } from "@/lib/api-client";

export function TelegramCard({ connected }: { connected: boolean }) {
  const queryClient = useQueryClient();
  const getLink = useTelegramLink();
  const [error, setError] = useState<string | null>(null);

  async function handleConnect() {
    setError(null);
    try {
      const { link } = await getLink.mutateAsync();
      window.open(link, "_blank", "noopener,noreferrer");
      // The actual link-up happens server-side once the user taps Start in
      // Telegram — there's no push back to this tab, so refetch "me" the
      // next time they return to it instead of polling in the meantime.
      window.addEventListener(
        "focus",
        () => queryClient.invalidateQueries({ queryKey: ["me"] }),
        { once: true }
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Xatolik yuz berdi");
    }
  }

  return (
    <div className="flex flex-col gap-2 rounded-xl border border-neutral-200 p-4 dark:border-neutral-800">
      <h2 className="text-sm font-semibold text-neutral-700 dark:text-neutral-300">
        Telegram eslatmalari
      </h2>
      <p className="text-xs text-neutral-500">
        Kuniga bir necha marta — bugungi qazo va vazifa holatingiz Telegram botga yuboriladi.
      </p>
      {connected ? (
        <span className="text-sm font-medium text-emerald-600 dark:text-emerald-400">
          ✅ Ulangan
        </span>
      ) : (
        <button
          type="button"
          onClick={handleConnect}
          disabled={getLink.isPending}
          className="min-h-9 w-fit rounded-lg bg-emerald-600 px-3 text-sm font-medium text-white disabled:opacity-50"
        >
          Telegram bilan ulanish
        </button>
      )}
      {error && <p className="text-sm text-red-600">{error}</p>}
    </div>
  );
}
