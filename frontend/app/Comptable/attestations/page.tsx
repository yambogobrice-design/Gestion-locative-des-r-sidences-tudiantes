"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card, { Bandeau, Champ } from "@/Component/Card";
import Icon from "@/Component/Icon";
import Logo2iE from "@/Component/Logo2iE";
import { Attestation, aujourdhui, formatDate, formatFCFA, nomComplet } from "@/lib/data";
import { useResiGest } from "@/lib/store";

const ANNEES_ATTESTATION = ["2025-2026", "2026-2027"];

/** Attestation « à jour » d'un ancien étudiant (US12). */
export default function Attestations() {
  const { etat, dispatch, session } = useResiGest();
  const [recherche, setRecherche] = useState("");
  const [etudiantId, setEtudiantId] = useState<string | null>(null);
  const [annee, setAnnee] = useState(ANNEES_ATTESTATION[ANNEES_ATTESTATION.length - 1]);
  const [apercu, setApercu] = useState<Attestation | null>(null);

  const q = recherche.trim().toLowerCase();
  const resultats = q.length < 2 ? [] : etat.etudiants.filter((e) => [e.matricule, e.nom, e.prenom].some((v) => v.toLowerCase().includes(q))).slice(0, 6);
  const etu = etat.etudiants.find((e) => e.id === etudiantId);
  // Même règle que l'API : seuls les loyers échus et non réglés bloquent l'attestation.
  const impayes = etu
    ? etat.paiements.filter((p) => p.etudiantId === etu.id && p.statut === "en_attente" && p.nature === "loyer" && (!p.echeance || p.echeance < aujourdhui()))
    : [];
  const du = impayes.reduce((s, p) => s + (p.reste ?? p.montant), 0);
  const existante = etu && etat.attestations.find((a) => a.etudiantId === etu.id && a.annee === annee);

  return (
    <>
      <EnTetePage titre="Attestations" description="Délivrez l'attestation « à jour » d'un ancien étudiant après contrôle de son solde (US12)." />

      <div className="grid items-start gap-6 lg:grid-cols-[1fr_1fr]">
        <Card title="Rechercher un étudiant">
          <label className="input w-full">
            <Icon name="search" className="size-4 opacity-50" />
            <input placeholder="Matricule ou nom (ex. 2iE-22-0187)" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
          </label>
          {resultats.length > 0 && (
            <ul className="mt-3 divide-y divide-base-300 rounded-field border border-base-300">
              {resultats.map((e) => (
                <li key={e.id}>
                  <button
                    className={`flex w-full items-center justify-between px-3 py-2 text-left text-sm hover:bg-base-200 ${e.id === etudiantId ? "bg-primary/5" : ""}`}
                    onClick={() => {
                      setEtudiantId(e.id);
                      setApercu(null);
                    }}
                  >
                    <span>
                      {nomComplet(e)} <span className="font-mono text-xs text-base-content/60">{e.matricule}</span>
                    </span>
                    {e.ancien && <span className="badge badge-xs badge-soft badge-neutral">Ancien</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
          {q.length >= 2 && resultats.length === 0 && <p className="mt-3 text-sm text-base-content/60">Aucun étudiant trouvé.</p>}
          <p className="mt-3 text-xs text-base-content/50">Démo : 2026-0003 (à jour) · 2026-0002 (loyer impayé).</p>
        </Card>

        {etu && (
          <Card title={nomComplet(etu)} subtitle={`${etu.matricule} · ${etu.filiere}`}>
            <dl className="grid grid-cols-2 gap-4">
              <Champ label="Situation">{etu.ancien ? "Ancien étudiant" : "Étudiant inscrit"}</Champ>
              <Champ label="Reste dû">
                <span className={du ? "text-error" : "text-success"}>{formatFCFA(du)}</span>
              </Champ>
            </dl>
            <label className="mt-4 block">
              <span className="mb-1 block text-xs font-semibold">Année concernée</span>
              <select className="select select-sm w-48" value={annee} onChange={(e) => setAnnee(e.target.value)}>
                {ANNEES_ATTESTATION.map((a) => (
                  <option key={a}>{a}</option>
                ))}
              </select>
            </label>
            <div className="mt-4">
              {du > 0 ? (
                <Bandeau ton="error" titre="Attestation refusée">
                  {impayes.length} échéance(s) non réglée(s) pour {formatFCFA(du)}.
                </Bandeau>
              ) : existante ? (
                <Bandeau ton="info" titre={`Attestation ${existante.id} déjà délivrée`}>
                  Délivrée le {formatDate(existante.date)}.{" "}
                  <button className="link font-medium" onClick={() => setApercu(existante)}>
                    Afficher
                  </button>
                </Bandeau>
              ) : (
                <button
                  className="btn btn-primary btn-sm"
                  onClick={async () => {
                    if (await dispatch({ type: "delivrerAttestation", etudiantId: etu.id, annee, auteur: session?.nom ?? "Comptable" }))
                      setApercu({ id: "…", etudiantId: etu.id, annee, date: aujourdhui(), auteur: session?.nom ?? "Comptable" });
                  }}
                >
                  <Icon name="award" className="size-4" /> Délivrer l&apos;attestation
                </button>
              )}
            </div>
          </Card>
        )}
      </div>

      {apercu && etu && (
        <Card
          className="mt-6"
          title="Attestation"
          actions={
            <button className="btn btn-sm btn-outline border-base-300" onClick={() => window.print()}>
              <Icon name="printer" className="size-4" /> Imprimer
            </button>
          }
        >
          <article className="zone-impression w-full p-6 text-sm leading-relaxed">
            <Logo2iE taille="sm" avecNom />
            <h2 className="mt-6 text-center text-lg font-bold">Attestation de situation à jour</h2>
            <p className="mt-1 text-center font-mono text-xs text-base-content/60">
              {(etat.attestations.find((a) => a.etudiantId === etu.id && a.annee === apercu.annee) ?? apercu).id}
            </p>
            <p className="mt-6">
              La Direction des Services Généraux de 2iE atteste que <strong>{nomComplet(etu)}</strong>, matricule <strong>{etu.matricule}</strong>,
              est à jour de ses loyers et cautions de résidence pour l&apos;année universitaire <strong>{apercu.annee}</strong>.
            </p>
            <p className="mt-6 text-right">
              Ouagadougou, le {formatDate(apercu.date)}
              <br />
              {apercu.auteur}
            </p>
          </article>
        </Card>
      )}

      <Card flush className="mt-6" title="Attestations délivrées">
        {etat.attestations.length === 0 ? (
          <p className="p-5 text-sm text-base-content/60">Aucune attestation délivrée.</p>
        ) : (
          <table className="table table-sm">
            <thead className="bg-base-200/60">
              <tr>
                <th>Numéro</th>
                <th>Étudiant</th>
                <th>Année</th>
                <th>Délivrée le</th>
              </tr>
            </thead>
            <tbody>
              {etat.attestations.map((a) => (
                <tr key={a.id}>
                  <td className="font-mono text-xs">{a.id}</td>
                  <td>{nomComplet(etat.etudiants.find((e) => e.id === a.etudiantId))}</td>
                  <td>{a.annee}</td>
                  <td>{formatDate(a.date)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </>
  );
}
