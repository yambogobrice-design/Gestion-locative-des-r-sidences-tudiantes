"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import { StatutBadge } from "@/Component/Badge";
import Card from "@/Component/Card";
import Icon from "@/Component/Icon";
import Modal from "@/Component/Modal";
import { BATIMENTS, Chambre, formatDate, formatFCFA, genreBatiment, placesLibres, TARIFS } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function AttributionPage() {
  const { etat, dispatch, session, demandeCiblee } = useResiGest();
  // Pré-sélection depuis le bouton « Attribuer une chambre » du dossier de demande
  const [demandeId, setDemandeId] = useState<string | null>(demandeCiblee);
  const [mixte, setMixte] = useState(false);
  const [autreType, setAutreType] = useState(false);
  const [batiment, setBatiment] = useState("tous");
  const [chambreChoisie, setChambreChoisie] = useState<Chambre | null>(null);
  const [succes, setSucces] = useState<string | null>(null);

  const eligibles = etat.demandes
    .filter((d) => d.statut === "validee" || d.statut === "liste_attente")
    .sort((a, b) => (a.statut === b.statut ? a.dateDepot.localeCompare(b.dateDepot) : a.statut === "validee" ? -1 : 1));

  const demande = etat.demandes.find((d) => d.id === demandeId && (d.statut === "validee" || d.statut === "liste_attente")) ?? eligibles[0];
  const etu = demande ? etat.etudiants.find((e) => e.id === demande.etudiantId) : undefined;

  const candidates = !demande || !etu
    ? []
    : etat.chambres
      .filter((c) => placesLibres(c) > 0)
      .filter((c) => mixte || genreBatiment(c.batiment) === etu.sexe)
      .filter((c) => autreType || c.type === demande.typeSouhaite)
      .filter((c) => batiment === "tous" || c.batiment === batiment)
      .sort((a, b) => {
        const score = (c: Chambre) =>
          (c.id === demande.chambreReprise ? -100 : 0) +
          (genreBatiment(c.batiment) === etu.sexe ? 0 : 50) +
          (c.type === demande.typeSouhaite ? 0 : 20) +
          // Compléter d'abord les chambres doubles partiellement occupées
          (c.occupants.length > 0 ? -5 : 0);
        return score(a) - score(b) || a.id.localeCompare(b.id, "fr", { numeric: true });
      });

  return (
    <>
      <EnTetePage
        titre="Attribution des chambres"
        description="Sélectionnez une demande validée, puis une chambre compatible (bâtiment selon le sexe, type souhaité, places libres)."
      />

      {succes && (
        <div role="alert" className="alert alert-success alert-soft mb-6">
          <Icon name="check" />
          <span>{succes}</span>
          <button className="btn btn-ghost btn-xs" onClick={() => setSucces(null)}>
            ✕
          </button>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
        <Card title={`Demandes à loger (${eligibles.length})`}>
          {eligibles.length === 0 ? (
            <p className="text-sm text-base-content/60">Aucune demande validée en attente d&apos;attribution.</p>
          ) : (
            <ul className="-mx-2 space-y-1">
              {eligibles.map((d) => {
                const e = etat.etudiants.find((x) => x.id === d.etudiantId)!;
                const actif = d.id === demande?.id;
                return (
                  <li key={d.id}>
                    <button
                      onClick={() => {
                        setDemandeId(d.id);
                        setSucces(null);
                      }}
                      className={`w-full rounded-lg border px-3 py-2 text-left transition-colors ${
                        actif ? "border-primary bg-primary/5" : "border-transparent hover:bg-base-200"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium">
                          {e.prenom} {e.nom}
                        </span>
                        <StatutBadge statut={d.statut} />
                      </div>
                      <p className="mt-0.5 text-xs text-base-content/60">
                        {d.id} · {e.sexe === "M" ? "Garçon" : "Fille"} · {d.typeSouhaite}
                        {d.reprise && ` · reprise ${d.chambreReprise}`}
                      </p>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <Card
          title={
            demande && etu ? (
              <span>
                Chambres proposées pour {etu.prenom} {etu.nom}
              </span>
            ) : (
              "Chambres proposées"
            )
          }
          actions={
            demande && (
              <div className="flex flex-wrap items-center gap-4 text-sm">
                <select className="select select-sm w-36" value={batiment} onChange={(e) => setBatiment(e.target.value)}>
                  <option value="tous">Tous bâtiments</option>
                  {BATIMENTS.map((b) => (
                    <option key={b.code} value={b.code}>
                      {b.code} ({b.genre === "M" ? "garçons" : "filles"})
                    </option>
                  ))}
                </select>
                <label className="flex cursor-pointer items-center gap-2">
                  <input type="checkbox" className="toggle toggle-sm toggle-primary" checked={autreType} onChange={(e) => setAutreType(e.target.checked)} />
                  Autre type
                </label>
                <label className="flex cursor-pointer items-center gap-2" title="En cas de manque de chambres, les bâtiments peuvent devenir mixtes">
                  <input type="checkbox" className="toggle toggle-sm toggle-warning" checked={mixte} onChange={(e) => setMixte(e.target.checked)} />
                  Bâtiments mixtes
                </label>
              </div>
            )
          }
        >
          {!demande ? (
            <p className="text-sm text-base-content/60">Sélectionnez une demande à gauche.</p>
          ) : candidates.length === 0 ? (
            <div className="py-8 text-center">
              <p className="font-medium">Aucune chambre compatible disponible.</p>
              <p className="mt-1 text-sm text-base-content/60">
                Élargissez la recherche (autre type, bâtiments mixtes) ou laissez la demande en liste d&apos;attente.
              </p>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {candidates.map((c) => {
                const libres = placesLibres(c);
                const horsGenre = genreBatiment(c.batiment) !== etu!.sexe;
                const estReprise = c.id === demande.chambreReprise;
                return (
                  <div key={c.id} className={`rounded-box border p-4 ${estReprise ? "border-secondary bg-secondary/5" : "border-base-300"}`}>
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="text-lg font-semibold">{c.id}</p>
                        <p className="text-xs text-base-content/60">
                          Bâtiment {c.batiment} · étage {c.numero[0]} · {c.type}
                        </p>
                      </div>
                      <span className="badge badge-sm badge-success badge-soft">
                        {libres} place{libres > 1 ? "s" : ""}
                      </span>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-1">
                      {estReprise && <span className="badge badge-xs badge-secondary">Sa chambre actuelle</span>}
                      {c.occupants.length > 0 && <span className="badge badge-xs badge-ghost">Partagée avec 1 résident</span>}
                      {horsGenre && <span className="badge badge-xs badge-warning">Bâtiment mixte</span>}
                      {c.type !== demande.typeSouhaite && <span className="badge badge-xs badge-info badge-outline">Type différent</span>}
                    </div>
                    <p className="mt-3 text-xs text-base-content/60">Loyer : {formatFCFA(TARIFS.loyer[c.type])} / semestre</p>
                    <button className="btn btn-primary btn-sm mt-3 w-full" onClick={() => setChambreChoisie(c)}>
                      Attribuer
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      </div>

      {demande && etu && chambreChoisie && (
        <ConfirmationAttribution
          chambre={chambreChoisie}
          etudiantNom={`${etu.prenom} ${etu.nom}`}
          demandeId={demande.id}
          reprise={demande.reprise}
          onClose={() => setChambreChoisie(null)}
          onConfirm={(exceptionnelle) => {
            dispatch({ type: "attribuer", demandeId: demande.id, chambreId: chambreChoisie.id, exceptionnelle, auteur: session?.nom ?? "Gestionnaire DSG" });
            setSucces(
              `Chambre ${chambreChoisie.id} attribuée à ${etu.prenom} ${etu.nom}. Le concierge peut remettre les clés ; ${
                demande.reprise ? "le loyer" : "le loyer et la caution"
              } sont transmis à la comptabilité.`,
            );
            setChambreChoisie(null);
            setDemandeId(null);
          }}
        />
      )}
    </>
  );
}

function ConfirmationAttribution({
  chambre,
  etudiantNom,
  demandeId,
  reprise,
  onClose,
  onConfirm,
}: {
  chambre: Chambre;
  etudiantNom: string;
  demandeId: string;
  reprise: boolean;
  onClose: () => void;
  onConfirm: (ex?: { debut: string; fin: string; autorisePar: string }) => void;
}) {
  const [exceptionnelle, setExceptionnelle] = useState(false);
  const [debut, setDebut] = useState("");
  const [fin, setFin] = useState("");
  const [autorisePar, setAutorisePar] = useState("");
  const [erreur, setErreur] = useState("");

  const confirmer = () => {
    if (exceptionnelle) {
      if (!debut || !fin || !autorisePar.trim()) return setErreur("Renseignez la période et la personne habilitée qui autorise.");
      if (fin < debut) return setErreur("La date de fin doit être postérieure à la date de début.");
      onConfirm({ debut: formatDate(debut), fin: formatDate(fin), autorisePar: autorisePar.trim() });
    } else onConfirm();
  };

  return (
    <Modal
      open
      onClose={onClose}
      title="Confirmer l'attribution"
      footer={
        <>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            Annuler
          </button>
          <button className="btn btn-primary btn-sm" onClick={confirmer}>
            <Icon name="key" className="size-4" /> Confirmer l&apos;attribution
          </button>
        </>
      }
    >
      <div className="rounded-box bg-base-200 p-4 text-sm">
        <p>
          <span className="text-base-content/60">Étudiant :</span> <strong>{etudiantNom}</strong> ({demandeId})
        </p>
        <p className="mt-1">
          <span className="text-base-content/60">Chambre :</span> <strong>{chambre.id}</strong> · {chambre.type}
        </p>
        <p className="mt-1">
          <span className="text-base-content/60">À régler :</span> loyer {formatFCFA(TARIFS.loyer[chambre.type])}
          {reprise ? " (caution dispensée, reprise)" : ` + caution ${formatFCFA(TARIFS.caution)}`}
        </p>
      </div>

      <label className="mt-4 flex cursor-pointer items-start gap-3">
        <input type="checkbox" className="checkbox checkbox-sm checkbox-warning mt-0.5" checked={exceptionnelle} onChange={(e) => setExceptionnelle(e.target.checked)} />
        <span className="text-sm">
          <span className="font-medium">Attribution exceptionnelle</span>
          <span className="block text-base-content/60">Occupation pour une période déterminée, sur autorisation d&apos;une personne habilitée.</span>
        </span>
      </label>

      {exceptionnelle && (
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <label>
            <span className="mb-1 block text-sm">Du</span>
            <input type="date" className="input input-sm w-full" value={debut} onChange={(e) => setDebut(e.target.value)} />
          </label>
          <label>
            <span className="mb-1 block text-sm">Au</span>
            <input type="date" className="input input-sm w-full" value={fin} onChange={(e) => setFin(e.target.value)} />
          </label>
          <label className="sm:col-span-2">
            <span className="mb-1 block text-sm">Autorisée par (personne habilitée)</span>
            <input className="input input-sm w-full" value={autorisePar} onChange={(e) => setAutorisePar(e.target.value)} placeholder="Nom et fonction" />
          </label>
        </div>
      )}
      {erreur && <p className="mt-3 text-sm text-error">{erreur}</p>}
    </Modal>
  );
}
