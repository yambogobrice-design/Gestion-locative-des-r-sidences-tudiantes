"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";
import { QuitusBadge } from "@/Component/Badge";
import { Bandeau, Champ } from "@/Component/Card";
import TitreEcran from "@/Component/TitreEcran";
import { imageAutorisee } from "@/lib/api";
import { formatDate, formatFCFA, MONTANT_QUITUS, SEMESTRE_COURANT, SEMESTRES } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

/** Photo du reçu de versement conservée par l'API (protégée, accessible via le jeton). */
function ApercuPreuve({ uuid }: { uuid: string }) {
  const [apercu, setApercu] = useState<{ uuid: string; url: string } | null>(null);

  useEffect(() => {
    if (!uuid) return;
    let actif = true;
    imageAutorisee(`/api/v1/quitus-semestriels/${uuid}/preuve-paiement`)
      .then((u) => {
        if (actif) setApercu({ uuid, url: u });
      })
      .catch(() => {
        /* image indisponible : le spinner reste affiché */
      });
    return () => {
      actif = false;
    };
  }, [uuid]);

  useEffect(
    () => () => {
      if (apercu) URL.revokeObjectURL(apercu.url);
    },
    [apercu],
  );

  const url = apercu && apercu.uuid === uuid ? apercu.url : null;
  if (!url) return <span className="loading loading-spinner loading-sm" />;
  return (
    // eslint-disable-next-line @next/next/no-img-element -- image protégée par jeton (URL d'objet) : next/image ne s'applique pas
    <img src={url} alt="Preuve de paiement" className="mt-2 max-h-64 rounded-box border border-base-300" />
  );
}

/** Quitus de début de semestre (US06, parcours corrigé). */
export default function QuitusSemestriel() {
  const { dispatch, session } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  const [semestre, setSemestre] = useState(SEMESTRE_COURANT);
  const [reference, setReference] = useState("");
  const [montant, setMontant] = useState(String(MONTANT_QUITUS));
  const [erreurs, setErreurs] = useState<{ reference?: string; montant?: string }>({});
  const [envoi, setEnvoi] = useState(false);
  const [fichier, setFichier] = useState<File | null>(null);
  const [envoiPreuve, setEnvoiPreuve] = useState(false);
  if (!etu) return null;

  const info = etu.quitusInfo;
  const modifiable = etu.quitus === "non_soumis" || etu.quitus === "rejete";

  async function envoyer(e: React.FormEvent) {
    e.preventDefault();
    if (!etu) return;
    const montantNb = Number(montant.replace(/\s/g, ""));
    const err: typeof erreurs = {};
    if (reference.trim().length < 4) err.reference = "Saisissez la référence du bordereau de versement.";
    if (!Number.isFinite(montantNb) || montantNb <= 0) err.montant = "Saisissez le montant versé.";
    setErreurs(err);
    if (Object.keys(err).length) return;
    setEnvoi(true);
    const ok = await dispatch({ type: "soumettreQuitus", etudiantId: etu.id, info: { semestre, reference: reference.trim().toUpperCase(), montantDeclare: montantNb } });
    setEnvoi(false);
    if (ok) setReference("");
  }

  return (
    <>
      <TitreEcran titre="Quitus semestriel" droite={info?.semestre ?? SEMESTRE_COURANT} />

      {etu.quitus === "soumis" && (
        <Bandeau ton="info" titre="En attente de validation">
          La comptabilité rapproche votre versement du relevé bancaire.
        </Bandeau>
      )}
      {etu.quitus === "valide" && (
        <Bandeau ton="success" titre="Quitus validé">
          Vous pouvez déposer votre demande de logement.{" "}
          <Link href="/Etudiants/demande" className="link font-medium">
            Déposer une demande
          </Link>
        </Bandeau>
      )}
      {etu.quitus === "rejete" && (
        <Bandeau ton="error" titre="Quitus refusé">
          Motif : {(info?.motif ?? "non précisé").replace(/[.\s]+$/, "")}. Corrigez puis renvoyez votre quitus.
        </Bandeau>
      )}

      {info && etu.quitus !== "non_soumis" && (
        <section className="mt-4 rounded-box border border-base-300 bg-base-100 p-4">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-sm font-semibold">Dernier envoi</p>
            <QuitusBadge statut={etu.quitus} />
          </div>
          <dl className="grid grid-cols-2 gap-4">
            <Champ label="Semestre">{info.semestre}</Champ>
            <Champ label="Référence">
              <span className="font-mono">{info.reference}</span>
            </Champ>
            <Champ label="Montant déclaré">{formatFCFA(info.montantDeclare)}</Champ>
            <Champ label="Envoyé le">{formatDate(info.dateEnvoi)}</Champ>
            {info.dateDecision && <Champ label="Décision le">{formatDate(info.dateDecision)}</Champ>}
          </dl>
        </section>
      )}

      {info && etu.quitus === "soumis" && (
        <section className="mt-4 rounded-box border border-base-300 bg-base-100 p-4">
          <p className="text-sm font-semibold">Preuve de paiement</p>
          <p className="text-xs text-base-content/70">
            Joignez la photo de votre reçu de versement : le comptable la vérifie avant de valider.
          </p>
          {info.preuveDisponible && info.uuid && <ApercuPreuve uuid={info.uuid} />}
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp,application/pdf"
            capture="environment"
            className="file-input file-input-sm mt-2 w-full"
            onChange={(e) => setFichier(e.target.files?.[0] ?? null)}
          />
          <button
            className="btn btn-primary btn-sm mt-2"
            disabled={!fichier || envoiPreuve}
            onClick={async () => {
              if (!fichier || !info.uuid) return;
              setEnvoiPreuve(true);
              const ok = await dispatch({ type: "joindrePreuve", quitusId: info.uuid, fichier });
              setEnvoiPreuve(false);
              if (ok) setFichier(null);
            }}
          >
            {envoiPreuve ? (
              <span className="loading loading-spinner loading-sm" />
            ) : info.preuveDisponible ? (
              "Remplacer la preuve"
            ) : (
              "Joindre la preuve"
            )}
          </button>
        </section>
      )}

      {modifiable && (
        <form onSubmit={envoyer} className="mt-4 space-y-4 rounded-box border border-base-300 bg-base-100 p-4" noValidate>
          <p className="text-sm text-base-content/70">Déclarez votre versement semestriel effectué à la banque.</p>
          <label className="block">
            <span className="mb-1 block text-xs font-semibold">Semestre</span>
            <select className="select w-full" value={semestre} onChange={(e) => setSemestre(e.target.value)}>
              {SEMESTRES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-semibold">Référence du bordereau</span>
            <input
              className={`input w-full font-mono ${erreurs.reference ? "input-error" : ""}`}
              placeholder="Ex. BOA-123456"
              value={reference}
              onChange={(e) => setReference(e.target.value)}
            />
            {erreurs.reference && <span className="mt-1 block text-xs text-error">{erreurs.reference}</span>}
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-semibold">Montant déclaré (FCFA)</span>
            <input
              inputMode="numeric"
              className={`input w-full ${erreurs.montant ? "input-error" : ""}`}
              value={montant}
              onChange={(e) => setMontant(e.target.value)}
            />
            {erreurs.montant && <span className="mt-1 block text-xs text-error">{erreurs.montant}</span>}
          </label>
          <button className="btn btn-primary w-full" disabled={envoi}>
            {envoi ? <span className="loading loading-spinner loading-sm" /> : etu.quitus === "rejete" ? "Renvoyer le quitus" : "Envoyer le quitus"}
          </button>
        </form>
      )}
    </>
  );
}
