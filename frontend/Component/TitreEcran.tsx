import Link from "next/link";
import React from "react";
import Icon from "./Icon";

/** Titre d'un écran mobile de l'espace étudiant (maquettes 2 à 4). */
export default function TitreEcran({ titre, sousTitre, droite, retour }: { titre: string; sousTitre?: string; droite?: React.ReactNode; retour?: string }) {
  return (
    <div className="mb-4 flex items-center gap-3">
      {retour && (
        <Link href={retour} className="btn btn-ghost btn-sm btn-square -ml-2" aria-label="Retour">
          <Icon name="back" className="size-5" />
        </Link>
      )}
      <div className="flex-1">
        <h1 className="text-xl font-bold">{titre}</h1>
        {sousTitre && <p className="text-xs text-base-content/60">{sousTitre}</p>}
      </div>
      {droite && <div className="text-sm text-base-content/60">{droite}</div>}
    </div>
  );
}
