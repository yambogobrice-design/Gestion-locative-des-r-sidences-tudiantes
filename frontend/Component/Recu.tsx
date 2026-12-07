"use client";

import Icon from "./Icon";
import Logo2iE from "./Logo2iE";
import { Chambre, Etudiant, formatDate, formatFCFA, montantVerse, nomComplet, Paiement, resteAPayer } from "@/lib/data";

/** Reçu de paiement imprimable (« Reçu PDF » : impression ou enregistrement en PDF par le navigateur). */
export default function Recu({ p, etu, chambre, onFermer }: { p: Paiement; etu?: Etudiant; chambre?: Chambre; onFermer: () => void }) {
  return (
    <section className="mb-5">
      <article className="zone-impression rounded-box border border-primary/40 bg-base-100 p-5 text-sm">
        <div className="flex items-start justify-between gap-3">
          <Logo2iE taille="sm" />
          <div className="text-right">
            <p className="font-mono font-bold">{p.recu}</p>
            <p className="text-xs text-base-content/60">{p.dateDernierVersement && formatDate(p.dateDernierVersement)}</p>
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
            <dt className="font-semibold">{resteAPayer(p) > 0 ? "Total versé sur l'échéance" : "Montant reçu"}</dt>
            <dd className="text-lg font-bold">{formatFCFA(montantVerse(p))}</dd>
          </div>
          {resteAPayer(p) > 0 && (
            <div className="flex justify-between gap-3">
              <dt className="text-base-content/60">Reste dû</dt>
              <dd className="font-medium">{formatFCFA(resteAPayer(p))}</dd>
            </div>
          )}
        </dl>
      </article>
      <div className="mt-3 flex gap-2 print:hidden">
        <button className="btn btn-primary btn-sm" onClick={() => window.print()}>
          <Icon name="printer" className="size-4" /> Imprimer ou enregistrer en PDF
        </button>
        <button className="btn btn-outline btn-sm border-base-300" onClick={onFermer}>
          Fermer
        </button>
      </div>
    </section>
  );
}
