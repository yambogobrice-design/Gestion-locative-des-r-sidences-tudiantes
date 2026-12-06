"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import React from "react";
import Icon, { NomIcone } from "./Icon";

export interface ItemNavigation {
  href: string;
  label: string;
  icon: NomIcone;
  badge?: number;
}

export default function Sidebar({ items, espace }: { items: ItemNavigation[]; espace: string }) {
  const pathname = usePathname();
  return (
    <aside className="flex min-h-full w-64 flex-col bg-neutral text-neutral-content">
      <div className="flex items-center gap-3 px-5 py-5">
        <span className="grid size-9 place-items-center rounded-lg bg-primary text-primary-content">
          <Icon name="building" />
        </span>
        <div className="leading-tight">
          <p className="font-semibold">ResiGest</p>
          <p className="text-xs text-neutral-content/60">{espace}</p>
        </div>
      </div>
      <nav className="flex-1 px-3">
        <ul className="space-y-1">
          {items.map((item) => {
            const actif = item.href === pathname || (item.href !== items[0].href && pathname.startsWith(item.href));
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                    actif ? "bg-primary text-primary-content" : "text-neutral-content/80 hover:bg-white/10"
                  }`}
                >
                  <Icon name={item.icon} className="size-[18px]" />
                  <span className="flex-1">{item.label}</span>
                  {!!item.badge && <span className="badge badge-sm badge-accent">{item.badge}</span>}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
      <p className="px-5 py-4 text-xs text-neutral-content/50">2iE · Campus de Ouagadougou</p>
    </aside>
  );
}
