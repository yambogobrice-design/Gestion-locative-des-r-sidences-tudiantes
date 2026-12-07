import React from "react";
import { LIBELLES_QUITUS, LIBELLES_STATUT, StatutDemande, StatutQuitus, TONS_STATUT } from "@/lib/data";

export function StatutBadge({ statut }: { statut: StatutDemande }) {
  return <span className={`badge badge-sm whitespace-nowrap ${TONS_STATUT[statut]}`}>{LIBELLES_STATUT[statut]}</span>;
}

const TONS_QUITUS: Record<StatutQuitus, string> = {
  non_soumis: "badge-neutral badge-soft",
  soumis: "badge-warning badge-soft",
  valide: "badge-success badge-soft",
  rejete: "badge-error badge-soft",
};

export function QuitusBadge({ statut }: { statut: StatutQuitus }) {
  return <span className={`badge badge-sm whitespace-nowrap ${TONS_QUITUS[statut]}`}>{LIBELLES_QUITUS[statut]}</span>;
}

export function Piece({ ok, label }: { ok: boolean; label: string }) {
  return (
    <li className="flex items-center gap-2 text-sm">
      <span className={`grid size-5 place-items-center rounded-full text-xs font-bold ${ok ? "bg-success text-success-content" : "bg-error/15 text-error"}`}>
        {ok ? "✓" : "!"}
      </span>
      <span className={ok ? "" : "text-error"}>{label}</span>
    </li>
  );
}
