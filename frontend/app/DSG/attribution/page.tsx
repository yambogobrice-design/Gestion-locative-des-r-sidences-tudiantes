"use client";

import React, { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import { StatutBadge } from "@/Component/Badge";
import Card from "@/Component/Card";
import Icon from "@/Component/Icon";
import { BATIMENTS, Chambre, formatDate, formatFCFA, genreBatiment, placesLibres, TARIFS, TypeChambre } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function AttributionPage() {
  const { etat, dispatch, session, demandeCiblee } = useResiGest();
  // Pré-sélection depuis le bouton « Attribuer une chambre » du dossier de demande
  const [demandeId, setDemandeId] = useState<string | null>(demandeCiblee);
  const [mixte, setMixte] = useState(false);
  const [typeFiltre, setTypeFiltre] = useState<"souhaite" | TypeChambre>("souhaite");
  const [batiment, setBatiment] = useState("tous");
  const [chambreChoisie, setChambreChoisie] = useState<string | null>(null);
  const [succes, setSucces] = useState<string | null>(null);

  const eligibles = etat.demandes
    .filter((d) => d.statut === "validee" || d.statut === "liste_attente")
    .sort((a, b) => (a.statut === b.statut ? a.dateDepot.localeCompare(b.dateDepot) : a.statut === "validee" ? -1 : 1));
  const prets = eligibles.filter((d) => d.statut === "validee").length;

  const demande = etat.demandes.find((d) => d.id === demandeId && (d.statut === "validee" || d.statut === "liste_attente")) ?? eligibles[0];
  const etu = demande ? etat.etudiants.find((e) => e.id === demande.etudiantId) : undefined;
  const type = typeFiltre === "souhaite" ? demande?.typeSouhaite : typeFiltre;

  const candidates = !demande || !etu
    ? []
    : etat.chambres
      .filter((c) => placesLibres(c) > 0)
      .filter((c) => mixte || genreBatiment(c.batiment) === etu.sexe)
      .filter((c) => c.type === type)
      .filter((c) => batiment === "tous" || c.batiment === batiment)
      .sort((a, b) => {
        const score = (c: Chambre) =>
          (c.id === demande.chambreReprise ? -100 : 0) +
          (genreBatiment(c.batiment) === etu.sexe ? 0 : 50) +
          // Compléter d'abord les chambres doubles partiellement occupées
          (c.occupants.length > 0 ? -5 : 0);
        return score(a) - score(b) || a.id.localeCompare(b.id, "fr", { numeric: true });
      });

  const choisirDemande = (id: string) => {
    setDemandeId(id);
    setTypeFiltre("souhaite");
    setChambreChoisie(null);
    setSucces(null);
  };

  return (
    <>
      <EnTetePage titre="Attribution d'une chambre" />

      {succes && (
        <div role="status" className="alert alert-success alert-soft mb-6">
          <Icon name="check" />
          <span>{succes}</span>
          <button className="btn btn-ghost btn-xs" onClick={() => setSucces(null)} aria-label="Fermer">
            ✕
          </button>
        </div>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[340px_1fr]">
        <Card
          flush
          title="Demandes validées"
          subtitle="Sélectionnez un dossier à attribuer"
          actions={<span className="badge badge-sm badge-soft badge-success">{prets} prêts</span>}
        >
          {eligibles.length === 0 ? (
            <p className="p-5 text-sm text-base-content/60">Aucune demande validée en attente d&apos;attribution.</p>
          ) : (
            <ul className="divide-y divide-base-300">
              {eligibles.map((d) => {
                const e = etat.etudiants.find((x) => x.id === d.etudiantId)!;
                const actif = d.id === demande?.id;
                return (
                  <li key={d.id}>
                    <button
                      onClick={() => choisirDemande(d.id)}
                      aria-pressed={actif}
                      className={`w-full border-l-4 px-4 py-3 text-left transition-colors ${actif ? "border-primary bg-primary/5" : "border-transparent hover:bg-base-200"}`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold">
                          {e.prenom} {e.nom}
                        </span>
                        <StatutBadge statut={d.statut} />
                      </div>
                      <p className="mt-0.5 font-mono text-xs text-base-content/60">
                        {e.matricule} · {d.id}
                      </p>
                      <p className="text-xs text-base-content/60">
                        Souhait : Chambre {d.typeSouhaite}
                        {d.reprise && ` · renouvellement ${d.chambreReprise ?? ""}`}
                      </p>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <div className="space-y-4">
          {demande && (
            <div className="flex flex-wrap items-center gap-4 rounded-box border border-base-300 bg-base-100 px-4 py-3 text-sm">
              <label className="flex items-center gap-2">
                Bâtiment :
                <select className="select select-sm w-36" value={batiment} onChange={(e) => setBatiment(e.target.value)}>
                  <option value="tous">Tous</option>
                  {BATIMENTS.map((b) => (
                    <option key={b.code} value={b.code}>
                      {b.code} ({b.genre === "M" ? "garçons" : "filles"})
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex items-center gap-2">
                Type :
                <select className="select select-sm w-36" value={type} onChange={(e) => setTypeFiltre(e.target.value as TypeChambre)}>
                  <option value="simple">Chambre simple</option>
                  <option value="double">Chambre double</option>
                </select>
              </label>
              <label className="flex cursor-pointer items-center gap-2" title="En cas de manque de chambres, les bâtiments peuvent devenir mixtes">
                <input type="checkbox" className="toggle toggle-sm toggle-primary" checked={mixte} onChange={(e) => setMixte(e.target.checked)} />
                Bâtiments mixtes
              </label>
              <span className="ml-auto text-base-content/60">
                {candidates.length} chambre{candidates.length > 1 ? "s" : ""} libre{candidates.length > 1 ? "s" : ""}
              </span>
            </div>
          )}

          {!demande ? (
            <p className="text-sm text-base-content/60">Sélectionnez une demande à gauche.</p>
          ) : candidates.length === 0 ? (
            <div className="rounded-box border border-base-300 bg-base-100 py-10 text-center">
              <p className="font-medium">Aucune chambre compatible disponible.</p>
              <p className="mt-1 text-sm text-base-content/60">
                Changez de type, autorisez les bâtiments mixtes ou laissez la demande en liste d&apos;attente.
              </p>
            </div>
          ) : (
            candidates.map((c, i) => {
              const libres = placesLibres(c);
              const estReprise = c.id === demande.chambreReprise;
              const choisie = c.id === chambreChoisie;
              return (
                <div key={c.id}>
                  <div className={`flex flex-wrap items-center gap-4 rounded-box border bg-base-100 p-4 ${choisie ? "border-primary" : "border-base-300"}`}>
                    <div className="min-w-0 flex-1">
                      <p className="flex flex-wrap items-center gap-2">
                        <span className="font-mono font-bold">{c.id}</span>
                        <span className="badge badge-xs badge-soft badge-success">Libre</span>
                        {estReprise && <span className="badge badge-xs badge-soft badge-info">Sa chambre actuelle</span>}
                        {genreBatiment(c.batiment) !== etu!.sexe && <span className="badge badge-xs badge-soft badge-warning">Bâtiment mixte</span>}
                      </p>
                      <p className="mt-1 text-xs text-base-content/60">
                        Bâtiment {c.batiment} · Chambre {c.type} · Capacité {c.capacite} place{c.capacite > 1 ? "s" : ""}
                        {c.occupants.length > 0 && " · partagée avec 1 résident"}
                      </p>
                      <p className="mt-1 text-xs">
                        <span className="font-medium text-success">
                          {libres} place{libres > 1 ? "s" : ""} disponible{libres > 1 ? "s" : ""}
                        </span>
                        <span className="ml-3 font-semibold">{formatFCFA(c.loyerSemestre ?? TARIFS.loyer[c.type])} / semestre</span>
                      </p>
                    </div>
                    <button className={`btn btn-sm ${i === 0 || choisie ? "btn-primary" : "btn-outline border-base-300"}`} onClick={() => setChambreChoisie(c.id)}>
                      Attribuer la chambre
                    </button>
                  </div>
                  {choisie && etu && (
                    <ConfirmationAttribution
                      chambre={c}
                      etudiant={`${etu.prenom} ${etu.nom} (${etu.matricule})`}
                      avecCaution={demande.avecCaution}
                      onClose={() => setChambreChoisie(null)}
                      onConfirm={async (exceptionnelle) => {
                        const ok = await dispatch({ type: "attribuer", demandeId: demande.id, chambreId: c.id, exceptionnelle, auteur: session?.nom ?? "Gestionnaire DSG" });
                        if (!ok) return;
                        setSucces(
                          `Chambre ${c.id} attribuée à ${etu.prenom} ${etu.nom}. Le concierge peut remettre les clés ; ${
                            demande.avecCaution ? "le loyer et la caution sont transmis" : "le loyer est transmis"
                          } à la comptabilité.`,
                        );
                        setChambreChoisie(null);
                        setDemandeId(null);
                      }}
                    />
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </>
  );
}

function ConfirmationAttribution({
  chambre,
  etudiant,
  avecCaution,
  onClose,
  onConfirm,
}: {
  chambre: Chambre;
  etudiant: string;
  avecCaution: boolean;
  onClose: () => void;
  onConfirm: (ex?: { debut: string; fin: string; autorisePar: string }) => Promise<void>;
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

  const lignes: [string, React.ReactNode][] = [
    ["Étudiant(e)", etudiant],
    ["Chambre attribuée", <span key="c" className="font-mono text-primary">{chambre.id} ({chambre.type})</span>],
    ["Loyer semestriel", formatFCFA(chambre.loyerSemestre ?? TARIFS.loyer[chambre.type])],
    ["Caution", avecCaution ? formatFCFA(TARIFS.caution) : "Non demandée"],
  ];

  return (
    <section className="mt-3 rounded-box border border-primary/40 bg-base-100 p-4 shadow-sm" aria-label="Confirmer l'attribution">
      <div className="flex items-start gap-3">
        <span className="grid size-9 place-items-center rounded-lg bg-primary/10 text-primary">
          <Icon name="key" className="size-4" />
        </span>
        <div className="flex-1">
          <p className="font-semibold">Confirmer l&apos;attribution</p>
          <p className="text-xs text-base-content/60">Vérifiez les détails avant validation</p>
        </div>
        <button className="btn btn-ghost btn-xs btn-square" onClick={onClose} aria-label="Fermer">
          ✕
        </button>
      </div>
      <dl className="mt-3 divide-y divide-base-300 rounded-field border border-base-300 text-sm">
        {lignes.map(([l, v]) => (
          <div key={l} className="flex justify-between gap-3 px-3 py-2">
            <dt className="text-base-content/60">{l}</dt>
            <dd className="text-right font-medium">{v}</dd>
          </div>
        ))}
      </dl>

      <label className="mt-3 flex cursor-pointer items-start gap-3">
        <input type="checkbox" className="checkbox checkbox-sm checkbox-primary mt-0.5" checked={exceptionnelle} onChange={(e) => setExceptionnelle(e.target.checked)} />
        <span className="text-sm">
          <span className="font-medium">Attribution exceptionnelle</span>
          <span className="block text-xs text-base-content/60">Occupation pour une période déterminée, sur autorisation d&apos;une personne habilitée.</span>
        </span>
      </label>
      {exceptionnelle && (
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          <label>
            <span className="mb-1 block text-xs">Du</span>
            <input type="date" className="input input-sm w-full" value={debut} onChange={(e) => setDebut(e.target.value)} />
          </label>
          <label>
            <span className="mb-1 block text-xs">Au</span>
            <input type="date" className="input input-sm w-full" value={fin} onChange={(e) => setFin(e.target.value)} />
          </label>
          <label>
            <span className="mb-1 block text-xs">Autorisée par</span>
            <input className="input input-sm w-full" value={autorisePar} onChange={(e) => setAutorisePar(e.target.value)} placeholder="Nom et fonction" />
          </label>
        </div>
      )}
      {erreur && <p className="mt-2 text-sm text-error">{erreur}</p>}

      <div className="mt-4 flex justify-end gap-2">
        <button className="btn btn-sm btn-outline border-base-300" onClick={onClose}>
          Annuler
        </button>
        <button className="btn btn-sm btn-primary" onClick={confirmer}>
          Confirmer l&apos;attribution
        </button>
      </div>
    </section>
  );
}
