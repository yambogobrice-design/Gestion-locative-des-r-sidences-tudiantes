"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import React from "react";
import { ANNEE_COURANTE } from "@/lib/data";
import Icon, { NomIcone } from "./Icon";
import { Pastille2iE } from "./Logo2iE";

export interface ItemNavigation {
  href: string;
  label: string;
  icon: NomIcone;
  badge?: number;
}

/** Entrée de menu active : correspondance exacte, ou sous-page d'une entrée autre que l'accueil. */
export function itemActif(items: ItemNavigation[], pathname: string) {
  return (
    items.find((i) => i.href === pathname) ??
    [...items].sort((a, b) => b.href.length - a.href.length).find((i) => i.href !== items[0].href && pathname.startsWith(i.href + "/"))
  );
}

export default function Sidebar({ items, espace }: { items: ItemNavigation[]; espace: string }) {
  const pathname = usePathname();
  const actif = itemActif(items, pathname);
  return (
    <aside className="flex min-h-full w-64 flex-col border-r border-base-300 bg-base-100">
      <div className="flex h-16 items-center gap-3 border-b border-base-300 px-4">
        <Pastille2iE />
        <div className="leading-tight">
          <p className="font-semibold text-primary">ResiGest</p>
          <p className="text-xs text-base-content/60">{espace}</p>
        </div>
      </div>
      <nav className="flex-1 p-3">
        <ul className="space-y-1">
          {items.map((item) => {
            const estActif = item.href === actif?.href;
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  aria-current={estActif ? "page" : undefined}
                  className={`flex items-center gap-3 rounded-field px-3 py-2 text-sm transition-colors ${
                    estActif ? "bg-primary/10 font-medium text-primary" : "text-base-content/75 hover:bg-base-200"
                  }`}
                >
                  <Icon name={item.icon} className="size-[18px]" />
                  <span className="flex-1">{item.label}</span>
                  {!!item.badge && <span className="badge badge-sm badge-secondary">{item.badge}</span>}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
      <p className="border-t border-base-300 px-4 py-3 text-xs text-base-content/50">Année universitaire {ANNEE_COURANTE}</p>
    </aside>
  );
}
