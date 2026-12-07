"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Bandeau } from "@/Component/Card";
import TitreEcran from "@/Component/TitreEcran";
import { ANNEE_COURANTE, ANNEES, CAMPUS, formatFCFA, TARIFS, TypeChambre } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

/** Formulaire US02 (maquette 2). */
export default function DemandeLogement() {
  const { etat, dispatch, session } = useResiGest();
  const router = useRouter();
  const etu = useEtudiant(session?.etudiantId);
  const [annee, setAnnee] = useState(ANNEE_COURANTE);
  const [type, setType] = useState<TypeChambre>("double");
  const [renouvellement, setRenouvellement] = useState(false);
  const [chambreActuelle, setChambreActuelle] = useState("");
  const [avecCaution, setAvecCaution] = useState(true);
  // Contrôle anticipé de la règle DEMANDE_ACTIVE de l'API, affiché au niveau de l'année
  const [demandeActive, setDemandeActive] = useState(false);
  const [envoi, setEnvoi] = useState(false);
  if (!etu) return null;

  const quitusValide = etu.quitus === "valide";
  const autorise = etu.autorisationAcces;

  async function envoyer(e: React.FormEvent) {
    e.preventDefault();
    if (!etu || !quitusValide || !autorise) return;
    const active = etat.demandes.some((d) => d.etudiantId === etu.id && d.annee === annee && d.statut !== "rejetee" && d.statut !== "annulee");
    if (active) return setDemandeActive(true);
    setEnvoi(true);
    const ok = await dispatch({
      type: "deposer",
      etudiantId: etu.id,
      annee,
      typeSouhaite: type,
      reprise: renouvellement,
      chambreReprise: renouvellement ? chambreActuelle.trim().toUpperCase() || undefined : undefined,
      avecCaution,
      auteur: `${etu.prenom} ${etu.nom}`,
    });
    setEnvoi(false);
    if (ok) router.push("/Etudiants");
  }

  return (
    <>
      <TitreEcran titre="Demande de logement" sousTitre={`Campus ${CAMPUS} · 2iE`} retour="/Etudiants" />

      {demandeActive && (
        <Bandeau ton="error" titre="Envoi bloqué" className="mb-4">
          Vous avez déjà une demande active pour cette année.
        </Bandeau>
      )}
      {!quitusValide && (
        <Bandeau ton="warning" titre="Quitus non validé" className="mb-4">
          Le dépôt est disponible après validation de votre quitus par la comptabilité.{" "}
          <Link href="/Etudiants/verification" className="link font-medium">
            Voir mon quitus
          </Link>
        </Bandeau>
      )}

      {quitusValide && !autorise && (
        <Bandeau ton="warning" titre="Autorisation d'accès manquante" className="mb-4">
          Votre autorisation d&apos;accès au service de logement n&apos;est pas valide pour cette année. Rapprochez-vous de la DSG.
        </Bandeau>
      )}

      <form onSubmit={envoyer} className="space-y-5 rounded-box border border-base-300 bg-base-100 p-4">
        <label className="block">
          <span className="mb-1 block text-xs font-semibold">Année universitaire</span>
          <select
            className={`select w-full ${demandeActive ? "select-error" : ""}`}
            value={annee}
            onChange={(e) => {
              setAnnee(e.target.value);
              setDemandeActive(false);
            }}
          >
            {ANNEES.map((a) => (
              <option key={a}>{a}</option>
            ))}
          </select>
          {demandeActive && <span className="mt-1 block text-xs text-error">Vous avez déjà une demande active pour cette année.</span>}
        </label>

        <fieldset>
          <legend className="mb-2 text-xs font-semibold">Type de chambre souhaité</legend>
          <div className="grid grid-cols-2 gap-3">
            {(["simple", "double"] as TypeChambre[]).map((t) => (
              <label
                key={t}
                className={`cursor-pointer rounded-box border p-3 transition-colors has-focus-visible:outline-2 has-focus-visible:outline-primary ${
                  type === t ? "border-primary bg-primary/5" : "border-base-300 hover:border-base-content/30"
                }`}
              >
                <input type="radio" name="type" className="sr-only" checked={type === t} onChange={() => setType(t)} />
                <span className="block text-sm font-semibold capitalize">{t}</span>
                <span className="mt-0.5 block text-xs text-base-content/60">{formatFCFA(TARIFS.loyer[t])} / semestre</span>
              </label>
            ))}
          </div>
        </fieldset>

        <div className="divide-y divide-base-300 border-t border-base-300">
          <label className="flex cursor-pointer items-center justify-between gap-4 py-3">
            <span>
              <span className="block text-sm font-semibold">Renouvellement</span>
              <span className="block text-xs text-base-content/60">Reconduction de votre logement actuel</span>
            </span>
            <input
              type="checkbox"
              className="toggle toggle-primary"
              checked={renouvellement}
              onChange={(e) => {
                setRenouvellement(e.target.checked);
                // Pas de nouvelle caution pour une reconduction
                setAvecCaution(!e.target.checked);
              }}
            />
          </label>
          {renouvellement && (
            <label className="block py-3">
              <span className="mb-1 block text-xs font-semibold">Chambre actuelle (facultatif)</span>
              <input className="input w-full" placeholder="Ex. B3-105" value={chambreActuelle} onChange={(e) => setChambreActuelle(e.target.value)} />
            </label>
          )}
          <label className="flex cursor-pointer items-center justify-between gap-4 py-3">
            <span>
              <span className="block text-sm font-semibold">Avec caution</span>
              <span className="block text-xs text-base-content/60">Inclure le dépôt de garantie ({formatFCFA(TARIFS.caution)})</span>
            </span>
            <input type="checkbox" className="toggle toggle-primary" checked={avecCaution} onChange={(e) => setAvecCaution(e.target.checked)} />
          </label>
        </div>

        <button className="btn btn-primary w-full" disabled={!quitusValide || !autorise || envoi}>
          {envoi ? <span className="loading loading-spinner loading-sm" /> : "Envoyer la demande"}
        </button>
      </form>
    </>
  );
}
