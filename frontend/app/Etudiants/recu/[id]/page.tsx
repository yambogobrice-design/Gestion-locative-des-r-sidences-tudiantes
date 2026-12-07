"use client";

import { useParams } from "next/navigation";
import Icon from "@/Component/Icon";
import Logo2iE from "@/Component/Logo2iE";
import TitreEcran from "@/Component/TitreEcran";
import { formatDate, formatFCFA, nomComplet } from "@/lib/data";
import { useResiGest } from "@/lib/store";

/** Reçu de paiement imprimable (« Reçu PDF » : impression ou enregistrement en PDF par le navigateur). */
export default function Recu() {
  const { id } = useParams<{ id: string }>();
  const { etat, session } = useResiGest();
  const p = etat.paiements.find((x) => x.id === id && x.etudiantId === session?.etudiantId);
  const etu = etat.etudiants.find((e) => e.id === p?.etudiantId);
  const chambre = etat.chambres.find((c) => c.occupants.includes(p?.etudiantId ?? ""));

  if (!p || !p.recu) {
    return (
      <>
        <TitreEcran titre="Reçu" retour="/Etudiants/solde" />
        <p className="text-sm text-base-content/60">Reçu introuvable.</p>
      </>
    );
  }

  return (
    <>
      <TitreEcran titre="Reçu de paiement" retour="/Etudiants/solde" />
      <article className="zone-impression rounded-box border border-base-300 bg-base-100 p-5 text-sm">
        <div className="flex items-start justify-between gap-3">
          <Logo2iE taille="sm" />
          <div className="text-right">
            <p className="font-mono font-bold">{p.recu}</p>
            <p className="text-xs text-base-content/60">{p.datePaiement && formatDate(p.datePaiement)}</p>
          </div>
        </div>
        <p className="mt-4 text-xs text-base-content/60">Direction des Services Généraux · Résidences étudiantes</p>
        <dl className="mt-4 space-y-2">
          {[
            ["Étudiant", nomComplet(etu)],
            ["Matricule", etu?.matricule],
            ["Objet", p.nature === "loyer" ? `Loyer ${p.semestre}` : "Dépôt de garantie (caution)"],
            ["Chambre", chambre?.id ?? "—"],
          ].map(([l, v]) => (
            <div key={l} className="flex justify-between gap-3 border-b border-base-300 pb-2">
              <dt className="text-base-content/60">{l}</dt>
              <dd className="font-medium">{v}</dd>
            </div>
          ))}
          <div className="flex justify-between gap-3 pt-1">
            <dt className="font-semibold">Montant reçu</dt>
            <dd className="text-lg font-bold">{formatFCFA(p.montant)}</dd>
          </div>
        </dl>
      </article>
      <button className="btn btn-primary mt-4 w-full print:hidden" onClick={() => window.print()}>
        <Icon name="printer" className="size-4" /> Imprimer ou enregistrer en PDF
      </button>
    </>
  );
}
