"use client";

import { useState } from "react";
import Icon from "@/Component/Icon";
import Recu from "@/Component/Recu";
import TitreEcran from "@/Component/TitreEcran";
import { ANNEE_COURANTE, formatDate, formatFCFA, montantVerse, Paiement, resteAPayer } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

function libellePaiement(p: Paiement) {
  return p.nature === "caution" ? "Dépôt de garantie" : `Loyer · ${p.semestre}`;
}

/** Solde et historique des paiements (maquette 4, US08). */
export default function MonSolde() {
  const { etat, session } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  const [recuOuvert, setRecuOuvert] = useState<string | null>(null);
  if (!etu) return null;

  const paiements = etat.paiements.filter((p) => p.etudiantId === etu.id);
  const loyers = paiements.filter((p) => p.nature === "loyer");
  const paye = loyers.reduce((s, p) => s + montantVerse(p), 0);
  const restant = loyers.reduce((s, p) => s + resteAPayer(p), 0);
  const caution = paiements.find((p) => p.nature === "caution");
  const recuPaiement = paiements.find((p) => p.id === recuOuvert && p.recu);
  const historique = [...paiements].sort((a, b) => (b.datePaiement ?? b.echeance ?? "").localeCompare(a.datePaiement ?? a.echeance ?? ""));

  return (
    <>
      <TitreEcran titre="Mon solde" droite={ANNEE_COURANTE} />

      {recuPaiement && (
        <Recu
          p={recuPaiement}
          etu={etu}
          chambre={etat.chambres.find((c) => c.occupants.includes(etu.id))}
          onFermer={() => setRecuOuvert(null)}
        />
      )}

      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-box border border-base-300 bg-base-100 p-3">
          <div className="flex items-center justify-between gap-1">
            <p className="text-xs text-base-content/60">Payé</p>
            {restant === 0 && paye > 0 && <span className="badge badge-xs badge-soft badge-success">À jour</span>}
          </div>
          <p className="mt-1 text-xl font-bold tabular-nums">
            {paye.toLocaleString("fr-FR")} <span className="text-xs font-normal text-base-content/60">FCFA</span>
          </p>
        </div>
        <div className="rounded-box border border-base-300 bg-base-100 p-3">
          <div className="flex items-center justify-between gap-1">
            <p className="text-xs text-base-content/60">Restant</p>
            {restant > 0 && <span className="badge badge-xs badge-soft badge-warning">À régler</span>}
          </div>
          <p className="mt-1 text-xl font-bold tabular-nums">
            {restant.toLocaleString("fr-FR")} <span className="text-xs font-normal text-base-content/60">FCFA</span>
          </p>
        </div>
      </div>

      {caution && (
        <div className="mt-3 flex items-center gap-3 rounded-box border border-info/30 bg-info/5 p-3">
          <Icon name="shield" className="size-5 text-info" />
          <div className="flex-1">
            <p className="text-xs text-base-content/60">Caution {caution.statut === "valide" ? "déposée" : "à déposer"}</p>
            <p className="font-bold tabular-nums">{formatFCFA(caution.montant)}</p>
          </div>
          <span className={`badge badge-sm badge-soft ${caution.statut === "valide" ? "badge-success" : "badge-warning"}`}>
            {caution.statut === "valide" ? "Validée" : "En attente"}
          </span>
        </div>
      )}

      <div className="mb-2 mt-5 flex items-center justify-between">
        <h2 className="font-semibold">Historique des paiements</h2>
        <span className="text-xs text-base-content/60">{historique.length} opération(s)</span>
      </div>
      {historique.length === 0 ? (
        <p className="rounded-box border border-base-300 bg-base-100 p-4 text-sm text-base-content/60">
          Aucune échéance pour le moment. Elles apparaissent après l&apos;attribution de votre chambre.
        </p>
      ) : (
        <ul className="divide-y divide-base-300 rounded-box border border-base-300 bg-base-100">
          {historique.map((p) => (
            <li key={p.id} className="flex items-start justify-between gap-3 p-3">
              <div>
                <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
                  {libellePaiement(p)}
                  <span className={`badge badge-xs badge-soft ${p.nature === "loyer" ? "badge-success" : "badge-info"}`}>
                    {p.nature === "loyer" ? "Loyer" : "Caution"}
                  </span>
                </p>
                <p className="mt-0.5 text-xs text-base-content/60">
                  {p.datePaiement ? formatDate(p.datePaiement) : p.echeance ? `Échéance le ${formatDate(p.echeance)}` : "À régler à la banque"}
                </p>
              </div>
              <div className="text-right">
                <p className="text-sm font-bold tabular-nums">{formatFCFA(p.montant)}</p>
                {p.recu && resteAPayer(p) > 0 && <p className="text-xs text-warning">reste {formatFCFA(resteAPayer(p))}</p>}
                {p.recu ? (
                  <button
                    onClick={() => {
                      setRecuOuvert(p.id);
                      window.scrollTo({ top: 0, behavior: "smooth" });
                    }}
                    className="mt-0.5 inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                  >
                    <Icon name="receipt" className="size-3.5" /> Reçu PDF
                  </button>
                ) : (
                  <span className="badge badge-xs badge-soft badge-warning mt-1">À régler</span>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
