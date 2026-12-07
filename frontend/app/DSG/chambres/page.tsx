"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import Modal from "@/Component/Modal";
import { BATIMENTS, Chambre, formatDate, placesLibres } from "@/lib/data";
import { useResiGest } from "@/lib/store";

function statutChambre(c: Chambre) {
  if (c.etat === "maintenance") return { libelle: "Maintenance", classe: "border-base-300 bg-base-300/60 text-base-content/50" };
  if (c.occupants.length === 0) return { libelle: "Libre", classe: "border-primary/50 bg-primary/15 text-primary" };
  if (placesLibres(c) > 0) return { libelle: "1 place libre", classe: "border-primary/25 bg-secondary/60 text-primary/80" };
  return { libelle: "Complète", classe: "border-base-300 bg-base-200 text-base-content/60" };
}

export default function ChambresPage() {
  const { etat, dispatch } = useResiGest();
  const [filtre, setFiltre] = useState<"tous" | "libres">("tous");
  const [selection, setSelection] = useState<string | null>(null);
  const chambre = etat.chambres.find((c) => c.id === selection);

  return (
    <>
      <EnTetePage
        titre="Chambres"
        description="Vue en temps réel des chambres par bâtiment. Cliquez sur une chambre pour voir ses occupants."
        actions={
          <div role="tablist" className="tabs tabs-box tabs-sm">
            <button role="tab" className={`tab ${filtre === "tous" ? "tab-active" : ""}`} onClick={() => setFiltre("tous")}>
              Toutes
            </button>
            <button role="tab" className={`tab ${filtre === "libres" ? "tab-active" : ""}`} onClick={() => setFiltre("libres")}>
              Avec places libres
            </button>
          </div>
        }
      />

      <div className="mb-4 flex flex-wrap gap-4 text-xs text-base-content/70">
        {[
          ["bg-primary/30", "Libre"],
          ["bg-secondary", "Place libre (double)"],
          ["bg-base-200 border border-base-300", "Complète"],
          ["bg-base-300", "Maintenance"],
        ].map(([c, l]) => (
          <span key={l} className="flex items-center gap-2">
            <span className={`size-3 rounded ${c}`} /> {l}
          </span>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        {BATIMENTS.map((b) => {
          const cs = etat.chambres.filter((c) => c.batiment === b.code && (filtre === "tous" || placesLibres(c) > 0));
          const libres = etat.chambres.filter((c) => c.batiment === b.code).reduce((s, c) => s + placesLibres(c), 0);
          return (
            <Card
              key={b.code}
              title={
                <span className="flex items-center gap-2">
                  Bâtiment {b.code}
                  <span className={`badge badge-sm badge-soft ${b.genre === "M" ? "badge-info" : "badge-accent"}`}>{b.genre === "M" ? "Garçons" : "Filles"}</span>
                </span>
              }
              actions={<span className="text-sm text-base-content/60">{libres} place(s) libre(s)</span>}
            >
              {cs.length === 0 ? (
                <p className="text-sm text-base-content/60">Aucune chambre avec place libre.</p>
              ) : (
                <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
                  {cs.map((c) => {
                    const s = statutChambre(c);
                    return (
                      <button
                        key={c.id}
                        onClick={() => setSelection(c.id)}
                        className={`rounded-lg border p-2 text-left transition hover:shadow-sm ${s.classe}`}
                        title={`${c.id} · ${s.libelle}`}
                      >
                        <p className="text-sm font-semibold text-base-content">{c.numero}</p>
                        <p className="text-[11px] capitalize">{c.type}</p>
                        <p className="text-[11px] tabular-nums">
                          {c.occupants.length}/{c.capacite}
                        </p>
                      </button>
                    );
                  })}
                </div>
              )}
            </Card>
          );
        })}
      </div>

      {chambre && (
        <Modal
          open
          onClose={() => setSelection(null)}
          title={`Chambre ${chambre.id}`}
          footer={
            <button
              className="btn btn-sm btn-outline"
              disabled={chambre.occupants.length > 0}
              title={chambre.occupants.length > 0 ? "La chambre doit être vide" : ""}
              onClick={() => dispatch({ type: "basculerMaintenance", chambreId: chambre.id })}
            >
              {chambre.etat === "maintenance" ? "Remettre en service" : "Mettre en maintenance"}
            </button>
          }
        >
          <p className="text-sm text-base-content/70">
            Chambre {chambre.type} · capacité {chambre.capacite} · {statutChambre(chambre).libelle}
          </p>
          <h4 className="mb-2 mt-4 text-xs font-semibold uppercase tracking-wide text-base-content/50">Occupants</h4>
          {chambre.occupants.length === 0 ? (
            <p className="text-sm text-base-content/60">Aucun occupant.</p>
          ) : (
            <ul className="space-y-2">
              {chambre.occupants.map((id) => {
                const e = etat.etudiants.find((x) => x.id === id);
                const dem = etat.demandes.find((d) => d.etudiantId === id && d.chambreId === chambre.id);
                return (
                  <li key={id} className="rounded-lg bg-base-200 p-3 text-sm">
                    <p className="font-medium">
                      {e?.prenom} {e?.nom} <span className="font-normal text-base-content/60">· {e?.matricule}</span>
                    </p>
                    <p className="text-xs text-base-content/60">{e?.filiere}</p>
                    {dem?.exceptionnelle && (
                      <p className="mt-1 text-xs text-warning">
                        Occupation exceptionnelle du {dem.exceptionnelle.debut} au {dem.exceptionnelle.fin}, autorisée par {dem.exceptionnelle.autorisePar}
                      </p>
                    )}
                    {dem && !dem.clesRemises && <p className="mt-1 text-xs text-info">Clés pas encore remises par le concierge</p>}
                  </li>
                );
              })}
            </ul>
          )}
          {etat.etatsDesLieux.filter((x) => x.chambreId === chambre.id).length > 0 && (
            <>
              <h4 className="mb-2 mt-4 text-xs font-semibold uppercase tracking-wide text-base-content/50">États des lieux</h4>
              <ul className="space-y-1 text-sm">
                {etat.etatsDesLieux
                  .filter((x) => x.chambreId === chambre.id)
                  .map((x) => (
                    <li key={x.id}>
                      {formatDate(x.date)} · {x.type === "entree" ? "Entrée" : "Sortie"} · état {x.etat}
                      {x.observations && <span className="text-base-content/60"> — {x.observations}</span>}
                    </li>
                  ))}
              </ul>
            </>
          )}
        </Modal>
      )}
    </>
  );
}
