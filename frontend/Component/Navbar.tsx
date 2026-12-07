"use client";

import React from "react";
import Cloche from "./Cloche";
import Icon from "./Icon";

/** Barre supérieure des espaces personnel : titre de l'écran, utilisateur, déconnexion. */
export default function Navbar({
  titre,
  nom,
  role,
  drawerId,
  onDeconnexion,
}: {
  titre: string;
  nom: string;
  role: string;
  drawerId: string;
  onDeconnexion: () => void;
}) {
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-base-300 bg-base-100 px-4 lg:px-8">
      <label htmlFor={drawerId} className="btn btn-ghost btn-square btn-sm lg:hidden" aria-label="Ouvrir le menu">
        <Icon name="menu" />
      </label>
      <p className="truncate text-lg font-semibold">{titre}</p>
      <div className="ml-auto flex items-center gap-3">
        <Cloche />
        <p className="hidden text-sm font-medium sm:block">{nom}</p>
        <span className="badge badge-sm badge-soft badge-primary hidden sm:inline-flex">{role}</span>
        <button className="btn btn-outline btn-sm border-base-300" onClick={onDeconnexion}>
          <Icon name="logout" className="size-4" />
          <span className="hidden sm:inline">Déconnexion</span>
        </button>
      </div>
    </header>
  );
}
