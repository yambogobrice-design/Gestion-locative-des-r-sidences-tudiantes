"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import Modal from "@/Component/Modal";
import { EtatDesLieux, formatDate } from "@/lib/data";
import { useResiGest } from "@/lib/store";

type Cible = { mode: "entree"; demandeId: string; chambreId: string; etudiantId: string } | { mode: "sortie"; chambreId: string; etudiantId: string };

export default function ConciergePage() {
  const { etat, dispatch, session } = useResiGest();
  const [cible, setCible] = useState<Cible | null>(null);
  const [recherche, setRecherche] = useState("");
  const nom = (id: string) => {
    const e = etat.etudiants.find((x) => x.id === id);
    return e ? `${e.prenom} ${e.nom}` : id;
  };

  const aRemettre = etat.demandes.filter((d) => d.statut === "attribuee" && !d.clesRemises);
  const residents = etat.chambres
    .flatMap((c) => c.occupants.map((o) => ({ chambre: c, etudiantId: o })))
    .filter(({ chambre, etudiantId }) => {
      const q = recherche.trim().toLowerCase();
      return !q || chambre.id.toLowerCase().includes(q) || nom(etudiantId).toLowerCase().includes(q);
    });

  return (
    <>
      <EnTetePage titre="Clés & états des lieux" description="Remettez les clés après l'état des lieux d'entrée ; réalisez l'état des lieux de sortie et récupérez les clés." />

      <Card title={`Remises de clés en attente (${aRemettre.length})`}>
        {aRemettre.length === 0 ? (
          <p className="text-sm text-base-content/60">Aucune remise de clés en attente.</p>
        ) : (
          <ul className="divide-y divide-base-300">
            {aRemettre.map((d) => (
              <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="font-medium">
                    {nom(d.etudiantId)} → <span className="text-primary">{d.chambreId}</span>
                  </p>
                  <p className="text-xs text-base-content/60">
                    {d.id} · attribuée le {formatDate(d.historique[d.historique.length - 1].date)}
                  </p>
                </div>
                <button className="btn btn-primary btn-sm" onClick={() => setCible({ mode: "entree", demandeId: d.id, chambreId: d.chambreId!, etudiantId: d.etudiantId })}>
                  État des lieux d&apos;entrée & clés
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card
        className="mt-6"
        title="Résidents (sortie)"
        actions={<input className="input input-sm w-56" placeholder="Chambre ou nom" value={recherche} onChange={(e) => setRecherche(e.target.value)} />}
      >
        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Chambre</th>
                <th>Résident</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {residents.map(({ chambre, etudiantId }) => (
                <tr key={chambre.id + etudiantId}>
                  <td className="font-medium">{chambre.id}</td>
                  <td>{nom(etudiantId)}</td>
                  <td className="text-right">
                    <button className="btn btn-xs btn-outline" onClick={() => setCible({ mode: "sortie", chambreId: chambre.id, etudiantId })}>
                      État des lieux de sortie
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {cible && (
        <FormulaireEDL
          titre={`${cible.mode === "entree" ? "Entrée" : "Sortie"} · ${cible.chambreId} · ${nom(cible.etudiantId)}`}
          mode={cible.mode}
          onClose={() => setCible(null)}
          onValider={(etatChambre, observations) => {
            if (cible.mode === "entree")
              dispatch({
                type: "remettreCles",
                demandeId: cible.demandeId,
                edl: { chambreId: cible.chambreId, etudiantId: cible.etudiantId, etat: etatChambre, observations },
                auteur: session?.nom ?? "Concierge",
              });
            else dispatch({ type: "sortie", chambreId: cible.chambreId, etudiantId: cible.etudiantId, edl: { etat: etatChambre, observations } });
            setCible(null);
          }}
        />
      )}
    </>
  );
}

function FormulaireEDL({
  titre,
  mode,
  onClose,
  onValider,
}: {
  titre: string;
  mode: "entree" | "sortie";
  onClose: () => void;
  onValider: (etat: EtatDesLieux["etat"], observations: string) => void;
}) {
  const [etat, setEtat] = useState<EtatDesLieux["etat"]>("bon");
  const [observations, setObservations] = useState("");
  return (
    <Modal
      open
      onClose={onClose}
      title={titre}
      footer={
        <>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            Annuler
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => onValider(etat, observations.trim())}>
            {mode === "entree" ? "Valider et remettre les clés" : "Valider et récupérer les clés"}
          </button>
        </>
      }
    >
      <p className="mb-2 text-sm font-medium">État général de la chambre</p>
      <div className="join">
        {(["bon", "moyen", "degrade"] as const).map((v) => (
          <button key={v} type="button" className={`btn btn-sm join-item ${etat === v ? "btn-secondary" : "btn-outline"}`} onClick={() => setEtat(v)}>
            {v === "degrade" ? "Dégradé" : v[0].toUpperCase() + v.slice(1)}
          </button>
        ))}
      </div>
      <label className="mt-4 block">
        <span className="mb-1 block text-sm font-medium">Observations (mobilier, murs, sanitaires, clés…)</span>
        <textarea className="textarea w-full" rows={3} value={observations} onChange={(e) => setObservations(e.target.value)} />
      </label>
      {mode === "sortie" && etat === "degrade" && (
        <p className="mt-3 text-sm text-warning">Les coûts des dégradations seront déduits de la caution par le gestionnaire.</p>
      )}
    </Modal>
  );
}
