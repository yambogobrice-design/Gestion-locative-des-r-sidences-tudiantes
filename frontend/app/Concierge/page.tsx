"use client";

import Link from "next/link";
import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import Modal from "@/Component/Modal";
import { EtatDesLieux, formatDate } from "@/lib/data";
import { useResiGest } from "@/lib/store";

type Cible = { mode: "entree"; demandeId: string; chambreId: string; etudiantId: string };

export default function ConciergePage() {
  const { etat, dispatch, session } = useResiGest();
  const [cible, setCible] = useState<Cible | null>(null);
  const nom = (id: string) => {
    const e = etat.etudiants.find((x) => x.id === id);
    return e ? `${e.prenom} ${e.nom}` : id;
  };

  const aRemettre = etat.demandes.filter((d) => d.statut === "attribuee" && !d.clesRemises);

  return (
    <>
      <EnTetePage titre="Remise des clés" description="Réalisez l'état des lieux d'entrée puis remettez les clés à l'étudiant." />

      <Card title="Remises de clés en attente" actions={<span className="badge badge-sm badge-soft badge-warning">{aRemettre.length}</span>}>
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

      <p className="mt-4 text-sm text-base-content/60">
        Pour une sortie, utilisez le{" "}
        <Link href="/Concierge/passeport" className="link link-primary">
          passeport de sortie
        </Link>{" "}
        : les photos d&apos;entrée et de sortie y sont comparées zone par zone.
      </p>

      {cible && (
        <FormulaireEDL
          titre={`Entrée · ${cible.chambreId} · ${nom(cible.etudiantId)}`}
          onClose={() => setCible(null)}
          onValider={async (etatChambre, observations) => {
            const ok = await dispatch({
              type: "remettreCles",
              demandeId: cible.demandeId,
              edl: { chambreId: cible.chambreId, etudiantId: cible.etudiantId, etat: etatChambre, observations },
              auteur: session?.nom ?? "Concierge",
            });
            if (ok) setCible(null);
          }}
        />
      )}
    </>
  );
}

function FormulaireEDL({
  titre,
  onClose,
  onValider,
}: {
  titre: string;
  onClose: () => void;
  onValider: (etat: EtatDesLieux["etat"], observations: string) => Promise<void>;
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
            Valider et remettre les clés
          </button>
        </>
      }
    >
      <p className="mb-2 text-sm font-medium">État général de la chambre</p>
      <div className="join">
        {(["bon", "moyen", "degrade"] as const).map((v) => (
          <button key={v} type="button" className={`btn btn-sm join-item ${etat === v ? "btn-primary" : "btn-outline border-base-300"}`} onClick={() => setEtat(v)}>
            {v === "degrade" ? "Dégradé" : v[0].toUpperCase() + v.slice(1)}
          </button>
        ))}
      </div>
      <label className="mt-4 block">
        <span className="mb-1 block text-sm font-medium">Observations (mobilier, murs, sanitaires, clés…)</span>
        <textarea className="textarea w-full" rows={3} value={observations} onChange={(e) => setObservations(e.target.value)} />
      </label>
    </Modal>
  );
}
