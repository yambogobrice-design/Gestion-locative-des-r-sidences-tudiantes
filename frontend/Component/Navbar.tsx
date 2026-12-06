"use client";

import React from "react";
import Icon from "./Icon";

export default function Navbar({
  nom,
  role,
  drawerId,
  onDeconnexion,
}: {
  nom: string;
  role: string;
  drawerId: string;
  onDeconnexion: () => void;
}) {
  const initiales = nom
    .split(" ")
    .map((m) => m[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-base-300 bg-base-100/95 px-4 backdrop-blur lg:px-8">
      <label htmlFor={drawerId} className="btn btn-ghost btn-square btn-sm lg:hidden" aria-label="Ouvrir le menu">
        <Icon name="menu" />
      </label>
      <p className="hidden text-sm text-base-content/60 sm:block">Semestre S1 2026-2027</p>
      <div className="ml-auto flex items-center gap-3">
        <div className="text-right leading-tight">
          <p className="text-sm font-medium">{nom}</p>
          <p className="text-xs text-base-content/60">{role}</p>
        </div>
        <span className="grid size-9 place-items-center rounded-full bg-secondary text-sm font-semibold text-secondary-content">
          {initiales}
        </span>
        <button className="btn btn-ghost btn-sm" onClick={onDeconnexion} title="Se déconnecter">
          <Icon name="logout" className="size-4" />
          <span className="hidden sm:inline">Déconnexion</span>
        </button>
      </div>
    </header>
  );
}
