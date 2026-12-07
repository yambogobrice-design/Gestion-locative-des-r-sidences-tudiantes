import React from "react";
import Icon, { NomIcone } from "./Icon";

type Ton = "primary" | "success" | "warning" | "info" | "error" | "neutral";

const TONS_ICONE: Record<Ton, string> = {
  primary: "text-primary",
  success: "text-success",
  warning: "text-warning",
  info: "text-info",
  error: "text-error",
  neutral: "text-base-content/50",
};

/** Indicateur chiffré (maquette 5) : libellé, icône, valeur, précision colorée. */
export function StatCard({
  label,
  value,
  hint,
  icon,
  tone = "primary",
}: {
  label: string;
  value: React.ReactNode;
  hint?: string;
  icon?: NomIcone;
  tone?: Ton;
}) {
  return (
    <div className="rounded-box border border-base-300 bg-base-100 p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm text-base-content/60">{label}</p>
        {icon && <Icon name={icon} className={`size-5 ${TONS_ICONE[tone]}`} />}
      </div>
      <p className="mt-2 text-3xl font-bold tabular-nums">{value}</p>
      {hint && <p className={`mt-1 text-xs ${tone === "primary" || tone === "neutral" ? "text-base-content/60" : TONS_ICONE[tone]}`}>{hint}</p>}
    </div>
  );
}

export default function Card({
  title,
  subtitle,
  actions,
  children,
  className = "",
  flush = false,
}: {
  title?: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
  /** Contenu sans marge intérieure (tableaux, listes pleine largeur). */
  flush?: boolean;
}) {
  return (
    <section className={`rounded-box border border-base-300 bg-base-100 ${className}`}>
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-base-300 px-5 py-4">
          <div>
            {title && <h2 className="font-semibold">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-base-content/60">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className={flush ? "" : "p-5"}>{children}</div>
    </section>
  );
}

/** Ligne libellé / valeur des fiches de détail. */
export function Champ({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-base-content/60">{label}</dt>
      <dd className="mt-0.5 text-sm font-medium">{children}</dd>
    </div>
  );
}

/** Bandeau d'information (maquettes 2 et 3). */
export function Bandeau({
  ton,
  titre,
  children,
  className = "",
}: {
  ton: "info" | "error" | "success" | "warning";
  titre: string;
  children?: React.ReactNode;
  className?: string;
}) {
  const styles = {
    info: ["border-info/30 bg-info/10", "text-info", "info"],
    error: ["border-error/30 bg-error/10", "text-error", "alert"],
    success: ["border-success/30 bg-success/10", "text-success", "check"],
    warning: ["border-warning/30 bg-warning/10", "text-warning", "alert"],
  } as const;
  const [fond, texte, icone] = styles[ton];
  return (
    <div role={ton === "error" ? "alert" : "status"} className={`flex gap-3 rounded-box border p-4 ${fond} ${className}`}>
      <Icon name={icone} className={`mt-0.5 size-5 shrink-0 ${texte}`} />
      <div className="text-sm">
        <p className={`font-semibold ${texte}`}>{titre}</p>
        {children && <div className="mt-0.5 text-base-content/75">{children}</div>}
      </div>
    </div>
  );
}
