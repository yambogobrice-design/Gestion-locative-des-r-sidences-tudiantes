"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import { formatDate, formatFCFA, nomComplet } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function LoyersEtCautions() {
  const { etat, dispatch } = useResiGest();
  const [filtre, setFiltre] = useState<"en_attente" | "valide">("en_attente");
  const paiements = etat.paiements
    .filter((p) => p.statut === filtre)
    .sort((a, b) => (a.echeance ?? "").localeCompare(b.echeance ?? ""));

  return (
    <>
      <EnTetePage titre="Loyers et cautions" description="Enregistrez les loyers et cautions versés à la banque ; le reçu est émis à l'enregistrement." />
      <Card
        flush
        title="Échéances"
        actions={
          <div role="tablist" className="tabs tabs-box tabs-sm">
            <button role="tab" aria-selected={filtre === "en_attente"} className={`tab ${filtre === "en_attente" ? "tab-active" : ""}`} onClick={() => setFiltre("en_attente")}>
              À enregistrer
            </button>
            <button role="tab" aria-selected={filtre === "valide"} className={`tab ${filtre === "valide" ? "tab-active" : ""}`} onClick={() => setFiltre("valide")}>
              Payés
            </button>
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead className="bg-base-200/60">
              <tr>
                <th>Étudiant</th>
                <th>Nature</th>
                <th>{filtre === "valide" ? "Reçu" : "Échéance"}</th>
                <th className="text-right">Montant</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {paiements.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-base-content/60">
                    Rien à afficher.
                  </td>
                </tr>
              )}
              {paiements.map((p) => {
                const e = etat.etudiants.find((x) => x.id === p.etudiantId);
                return (
                  <tr key={p.id}>
                    <td>
                      <p className="font-medium">{nomComplet(e)}</p>
                      <p className="font-mono text-xs text-base-content/60">{e?.matricule}</p>
                    </td>
                    <td>
                      <span className={`badge badge-xs badge-soft ${p.nature === "loyer" ? "badge-success" : "badge-info"}`}>{p.nature === "loyer" ? "Loyer" : "Caution"}</span>
                      <span className="ml-2 text-xs text-base-content/60">{p.semestre}</span>
                    </td>
                    <td className="text-xs">
                      {filtre === "valide" ? (
                        <>
                          <span className="font-mono">{p.recu}</span>
                          <span className="block text-base-content/60">{p.datePaiement && formatDate(p.datePaiement)}</span>
                        </>
                      ) : (
                        (p.echeance && formatDate(p.echeance)) ?? "—"
                      )}
                    </td>
                    <td className="text-right tabular-nums">{formatFCFA(p.montant)}</td>
                    <td className="text-right">
                      {p.statut === "en_attente" && (
                        <button className="btn btn-xs btn-primary" onClick={() => dispatch({ type: "validerPaiement", paiementId: p.id })}>
                          Enregistrer et émettre le reçu
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
