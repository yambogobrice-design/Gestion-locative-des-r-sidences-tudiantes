import React from "react";
import Icon, { NomIcone } from "./Icon";

interface StatCardProps {
  label: string;
  value: React.ReactNode;
  hint?: string;
  icon?: NomIcone;
  tone?: "primary" | "secondary" | "accent" | "warning" | "info";
}

const TONS: Record<NonNullable<StatCardProps["tone"]>, string> = {
  primary: "bg-primary/10 text-primary",
  secondary: "bg-secondary/10 text-secondary",
  accent: "bg-accent/15 text-accent",
  warning: "bg-warning/10 text-warning",
  info: "bg-info/10 text-info",
};

export function StatCard({ label, value, hint, icon, tone = "primary" }: StatCardProps) {
  return (
    <div className="rounded-box border border-base-300 bg-base-100 p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm text-base-content/60">{label}</p>
          <p className="mt-1 text-3xl font-semibold tabular-nums">{value}</p>
        </div>
        {icon && (
          <span className={`grid size-10 place-items-center rounded-lg ${TONS[tone]}`}>
            <Icon name={icon} />
          </span>
        )}
      </div>
      {hint && <p className="mt-2 text-xs text-base-content/60">{hint}</p>}
    </div>
  );
}

export default function Card({
  title,
  actions,
  children,
  className = "",
}: {
  title?: React.ReactNode;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`rounded-box border border-base-300 bg-base-100 ${className}`}>
      {(title || actions) && (
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-base-300 px-5 py-3">
          {title && <h2 className="font-semibold">{title}</h2>}
          {actions}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}
