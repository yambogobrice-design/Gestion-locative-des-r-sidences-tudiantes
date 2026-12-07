"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import Modal from "@/Component/Modal";
import { aujourdhui, formatDate, formatFCFA, nomComplet, Paiement } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function LoyersEtCautions() {
  const { etat } = useResiGest();
  const [filtre, setFiltre] = useState<"en_attente" | "valide">("en_attente");
  const [aEncaisser, setAEncaisser] = useState<Paiement | null>(null);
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
                    <td className="text-right tabular-nums">
                      {formatFCFA(p.montant)}
                      {p.statut === "en_attente" && p.reste !== undefined && p.reste < p.montant && (
                        <span className="block text-xs text-warning">reste {formatFCFA(p.reste)}</span>
                      )}
                    </td>
                    <td className="text-right">
                      {p.statut === "en_attente" && (
                        <button className="btn btn-xs btn-primary" onClick={() => setAEncaisser(p)}>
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

      {aEncaisser && <Encaissement paiement={aEncaisser} onClose={() => setAEncaisser(null)} />}
    </>
  );
}

/** Versement bancaire : la référence évite un double encaissement ; un versement partiel est admis. */
function Encaissement({ paiement, onClose }: { paiement: Paiement; onClose: () => void }) {
  const { etat, dispatch } = useResiGest();
  const reste = paiement.reste ?? paiement.montant;
  const [reference, setReference] = useState("");
  const [somme, setSomme] = useState(String(reste));
  const [date, setDate] = useState(aujourdhui());
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const e = etat.etudiants.find((x) => x.id === paiement.etudiantId);

  async function confirmer() {
    const valeur = Number(somme.replace(/\s/g, ""));
    if (reference.trim().length < 3) return setErreur("Saisissez la référence du versement bancaire.");
    if (!Number.isFinite(valeur) || valeur <= 0 || valeur > reste) return setErreur(`Le montant doit être compris entre 1 et ${formatFCFA(reste)}.`);
    if (!date) return setErreur("Indiquez la date du versement.");
    setEnvoi(true);
    const ok = await dispatch({ type: "validerPaiement", paiementId: paiement.id, reference: reference.trim().toUpperCase(), montant: valeur, date });
    setEnvoi(false);
    if (ok) onClose();
  }

  return (
    <Modal
      open
      onClose={onClose}
      title={`Enregistrer un versement · ${nomComplet(e)}`}
      footer={
        <>
          <button className="btn btn-sm btn-ghost" onClick={onClose}>
            Annuler
          </button>
          <button className="btn btn-sm btn-primary" disabled={envoi} onClick={confirmer}>
            {envoi ? <span className="loading loading-spinner loading-sm" /> : "Enregistrer et émettre le reçu"}
          </button>
        </>
      }
    >
      <p className="text-sm text-base-content/70">
        {paiement.nature === "loyer" ? "Loyer" : "Caution"} · {paiement.semestre}
        {paiement.chambre && ` · chambre ${paiement.chambre}`} · reste dû <strong>{formatFCFA(reste)}</strong>
      </p>
      <div className="mt-4 grid max-w-xl gap-4 sm:grid-cols-2">
        <label className="block sm:col-span-2">
          <span className="mb-1 block text-xs font-semibold">Référence du versement bancaire</span>
          <input
            className="input w-full font-mono"
            placeholder="Ex. VIR-BOA-123456"
            value={reference}
            onChange={(ev) => {
              setReference(ev.target.value);
              setErreur("");
            }}
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs font-semibold">Montant versé (FCFA)</span>
          <input inputMode="numeric" className="input w-full" value={somme} onChange={(ev) => setSomme(ev.target.value)} />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs font-semibold">Date du versement</span>
          <input type="date" className="input w-full" value={date} onChange={(ev) => setDate(ev.target.value)} />
        </label>
      </div>
      {erreur && <p className="mt-3 text-sm text-error">{erreur}</p>}
    </Modal>
  );
}
