import React from "react";
import { LIBELLES_STATUT, StatutDemande, StatutQuitus, TONS_STATUT } from "@/lib/data";

export function StatutBadge({ statut }: { statut: StatutDemande }) {
  return <span className={`badge badge-sm whitespace-nowrap ${TONS_STATUT[statut]}`}>{LIBELLES_STATUT[statut]}</span>;
}

const QUITUS: Record<StatutQuitus, [string, string]> = {
  non_soumis: ["Non soumis", "badge-ghost"],
  soumis: ["À valider", "badge-warning"],
  valide: ["Validé", "badge-success"],
  rejete: ["Rejeté", "badge-error"],
};

export function QuitusBadge({ statut }: { statut: StatutQuitus }) {
  const [libelle, ton] = QUITUS[statut];
  return <span className={`badge badge-sm whitespace-nowrap ${ton}`}>{libelle}</span>;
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
