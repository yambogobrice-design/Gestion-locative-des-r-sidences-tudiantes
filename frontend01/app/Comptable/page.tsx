"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card, { StatCard } from "@/Component/Card";
import { formatDate, formatFCFA } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function ComptablePage() {
  const { etat, dispatch } = useResiGest();
  const [filtre, setFiltre] = useState<"en_attente" | "valide">("en_attente");
  const etu = (id: string) => etat.etudiants.find((e) => e.id === id);

  const quitus = etat.etudiants.filter((e) => e.quitus === "soumis");
  const paiements = etat.paiements.filter((p) => p.statut === filtre);
  const encaisse = etat.paiements.filter((p) => p.statut === "valide").reduce((s, p) => s + p.montant, 0);
  const du = etat.paiements.filter((p) => p.statut === "en_attente").reduce((s, p) => s + p.montant, 0);

  return (
    <>
      <EnTetePage titre="Quitus & paiements" description="Validez les quitus de début de semestre et enregistrez les loyers et cautions versés à la banque." />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Quitus à valider" value={quitus.length} icon="file" tone="warning" />
        <StatCard label="Encaissé ce semestre" value={formatFCFA(encaisse)} icon="wallet" tone="secondary" />
        <StatCard label="Reste à percevoir" value={formatFCFA(du)} icon="clock" tone="info" />
      </div>

      <Card title="Quitus à valider" className="mt-6">
        {quitus.length === 0 ? (
          <p className="text-sm text-base-content/60">Aucun quitus en attente.</p>
        ) : (
          <ul className="divide-y divide-base-300">
            {quitus.map((e) => (
              <li key={e.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="font-medium">
                    {e.prenom} {e.nom} <span className="text-sm font-normal text-base-content/60">· {e.matricule}</span>
                  </p>
                  <p className="text-xs text-base-content/60">
                    Bordereau : <span className="font-mono">{e.quitusReference}</span>
                  </p>
                </div>
                <div className="flex gap-2">
                  <button className="btn btn-sm btn-outline btn-error" onClick={() => dispatch({ type: "deciderQuitus", etudiantId: e.id, valide: false })}>
                    Rejeter
                  </button>
                  <button className="btn btn-sm btn-primary" onClick={() => dispatch({ type: "deciderQuitus", etudiantId: e.id, valide: true })}>
                    Valider le quitus
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card
        title="Loyers et cautions"
        className="mt-6"
        actions={
          <div role="tablist" className="tabs tabs-box tabs-sm">
            <button role="tab" className={`tab ${filtre === "en_attente" ? "tab-active" : ""}`} onClick={() => setFiltre("en_attente")}>
              À enregistrer
            </button>
            <button role="tab" className={`tab ${filtre === "valide" ? "tab-active" : ""}`} onClick={() => setFiltre("valide")}>
              Payés
            </button>
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Étudiant</th>
                <th>Nature</th>
                <th>Montant</th>
                <th>{filtre === "valide" ? "Reçu" : ""}</th>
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
                const e = etu(p.etudiantId);
                return (
                  <tr key={p.id}>
                    <td>
                      {e?.prenom} {e?.nom}
                      <p className="text-xs text-base-content/60">{e?.matricule}</p>
                    </td>
                    <td className="capitalize">
                      {p.nature} <span className="text-xs text-base-content/60">· {p.semestre}</span>
                    </td>
                    <td className="tabular-nums">{formatFCFA(p.montant)}</td>
                    <td className="font-mono text-xs">
                      {p.recu && (
                        <>
                          {p.recu}
                          <span className="block font-sans text-base-content/60">{p.datePaiement && formatDate(p.datePaiement)}</span>
                        </>
                      )}
                    </td>
                    <td className="text-right">
                      {p.statut === "en_attente" && (
                        <button className="btn btn-xs btn-primary" onClick={() => dispatch({ type: "validerPaiement", paiementId: p.id })}>
                          Enregistrer & émettre le reçu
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
