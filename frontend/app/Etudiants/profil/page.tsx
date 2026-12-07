"use client";

import { QuitusBadge } from "@/Component/Badge";
import { Champ } from "@/Component/Card";
import TitreEcran from "@/Component/TitreEcran";
import { CAMPUS } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

export default function Profil() {
  const { etat, session } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  if (!etu) return null;
  const chambre = etat.chambres.find((c) => c.occupants.includes(etu.id));

  return (
    <>
      <TitreEcran titre="Profil" />
      <section className="rounded-box border border-base-300 bg-base-100 p-4">
        <p className="text-lg font-bold">
          {etu.prenom} {etu.nom}
        </p>
        <p className="font-mono text-xs text-base-content/60">{etu.matricule}</p>
        <dl className="mt-4 grid grid-cols-2 gap-4 border-t border-base-300 pt-4">
          <Champ label="Filière">{etu.filiere}</Champ>
          <Champ label="Campus">{CAMPUS}</Champ>
          <Champ label="Bâtiments">{etu.sexe === "M" ? "Garçons (B2 à B5)" : "Filles (B10, B11)"}</Champ>
          <Champ label="Chambre">{chambre?.id ?? "Aucune"}</Champ>
          <Champ label="Autorisation d'accès">{etu.autorisationAcces ? "Délivrée" : "En attente"}</Champ>
          <Champ label="Quitus">
            <QuitusBadge statut={etu.quitus} />
          </Champ>
          <div className="col-span-2">
            <Champ label="Contact">
              <span className="break-all">{etu.email}</span>
              <br />
              {etu.telephone}
            </Champ>
          </div>
        </dl>
      </section>
    </>
  );
}
