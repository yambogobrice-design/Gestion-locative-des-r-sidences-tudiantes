"use client";

import React, { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card, { Bandeau } from "@/Component/Card";
import Icon from "@/Component/Icon";
import {
  analyserPhotos,
  aujourdhui,
  Constat,
  formatFCFA,
  LIBELLES_CONSTAT,
  LIBELLES_DEGAT,
  LIBELLES_GRAVITE,
  montantConstat,
  nomComplet,
  Passeport,
  retenueProposee,
  TARIFS,
  ZONES,
} from "@/lib/data";
import { useResiGest } from "@/lib/store";

const COULEURS_STATUT: Record<Constat["statut"], string> = {
  NOUVELLE: "#b91c1c",
  A_VERIFIER: "#b45309",
  PREEXISTANT: "#1a7fb5",
  DOUBLON: "#475569",
  REJETE: "#475569",
};

/**
 * Illustration de la photo d'une zone, en attendant les vraies photos du module ia/.
 * Les dégradations sont dessinées aux positions renvoyées par l'analyse et encadrées.
 */
function PhotoZone({ zone, constats, cote }: { zone: string; constats: Constat[]; cote: "entree" | "sortie" }) {
  const visibles = constats.filter((c) => cote === "sortie" || c.statut === "PREEXISTANT");
  return (
    <svg viewBox="0 0 100 70" className="w-full rounded-field border border-base-300 bg-[#efe6d8]" role="img" aria-label={`Photo ${cote === "entree" ? "d'entrée" : "de sortie"} · ${ZONES[zone]}`}>
      <rect x="0" y="52" width="100" height="18" fill="#d8c6aa" />
      {zone === "porte" && <rect x="35" y="8" width="30" height="44" fill="#b08a5a" stroke="#7a5a35" />}
      {zone === "porte" && <circle cx="60" cy="32" r="1.5" fill="#444" />}
      {zone === "mur_lit" && <rect x="10" y="40" width="80" height="14" rx="2" fill="#7b8fa8" />}
      {zone === "bureau" && <rect x="15" y="36" width="60" height="4" fill="#8a6a45" />}
      {zone === "bureau" && <rect x="18" y="40" width="4" height="12" fill="#8a6a45" />}
      {zone === "bureau" && <rect x="68" y="40" width="4" height="12" fill="#8a6a45" />}
      {zone === "armoire" && <rect x="30" y="6" width="40" height="46" fill="#9c7b52" stroke="#6b5233" />}
      {zone === "armoire" && <line x1="50" y1="6" x2="50" y2="52" stroke="#6b5233" />}
      {zone === "fenetre" && <rect x="30" y="10" width="40" height="26" fill="#bcd7ea" stroke="#777" />}
      {zone === "sol" && <rect x="0" y="20" width="100" height="50" fill="#cdb894" />}
      {zone === "salle_eau" && <rect x="35" y="30" width="30" height="22" rx="3" fill="#f4f4f4" stroke="#999" />}
      {visibles.map((c) => {
        const x = c.bbox.x * 100;
        const y = c.bbox.y * 70;
        const l = c.bbox.l * 100;
        const h = c.bbox.h * 70;
        const couleur = COULEURS_STATUT[c.statut];
        return (
          <g key={c.id}>
            {c.type === "tache" && <ellipse cx={x + l / 2} cy={y + h / 2} rx={l / 2.4} ry={h / 2.6} fill="#6b4a2b" opacity="0.55" />}
            {c.type === "rayure_fissure" && <path d={`M${x + 1} ${y + h / 2} l${l / 3} -2 l${l / 3} 3 l${l / 3 - 2} -2`} stroke="#3d2b1a" strokeWidth="0.6" fill="none" />}
            {c.type === "trou_casse" && <circle cx={x + l / 2} cy={y + h / 2} r={Math.min(l, h) / 3} fill="#2a2018" />}
            {c.type === "autre" && <rect x={x + l / 4} y={y + h / 4} width={l / 2} height={h / 2} fill="#5c5c5c" opacity="0.5" />}
            {cote === "sortie" && <rect x={x} y={y} width={l} height={h} fill="none" stroke={couleur} strokeWidth="0.7" strokeDasharray={c.statut === "REJETE" ? "1.5 1" : undefined} />}
          </g>
        );
      })}
    </svg>
  );
}

export default function PasseportSortie() {
  const { etat, dispatch, session } = useResiGest();
  const auteur = session?.nom ?? "Concierge";
  const [qr, setQr] = useState("");
  const [chambreId, setChambreId] = useState<string | null>(null);
  const [erreurQr, setErreurQr] = useState("");
  const [etudiantId, setEtudiantId] = useState<string | null>(null);
  const [zone, setZone] = useState<string | null>(null);
  const [envoye, setEnvoye] = useState<string | null>(null);

  const chambre = etat.chambres.find((c) => c.id === chambreId);
  const passeport = etat.passeports.find((p) => p.chambreId === chambreId && p.etudiantId === etudiantId && p.statut === "ANALYSE");
  const enCours = etat.passeports.filter((p) => p.statut === "ANALYSE");
  const nom = (id: string) => nomComplet(etat.etudiants.find((e) => e.id === id));

  function scanner(e: React.FormEvent) {
    e.preventDefault();
    // Le QR collé sur la porte contient « RESIGEST:<chambre> » ; le code imprimé dessous est accepté aussi.
    const code = qr.trim().toUpperCase().replace(/^RESIGEST:/, "");
    const c = etat.chambres.find((x) => x.id === code);
    if (!c) return setErreurQr("QR inconnu : vérifiez le code de la chambre (ex. B2-104).");
    if (c.occupants.length === 0) return setErreurQr(`La chambre ${c.id} n'a aucune attribution active.`);
    setErreurQr("");
    setEnvoye(null);
    setChambreId(c.id);
    setEtudiantId(c.occupants.length === 1 ? c.occupants[0] : null);
    setZone(null);
  }

  function enregistrer(p: Passeport, action: string) {
    dispatch({ type: "enregistrerPasseport", passeport: { ...p, trace: [...p.trace, { date: aujourdhui(), action, auteur }] } });
  }

  function analyser() {
    if (!chambre || !etudiantId) return;
    const caution = etat.paiements.find((p) => p.etudiantId === etudiantId && p.nature === "caution" && p.statut === "valide")?.montant ?? TARIFS.caution;
    const p: Passeport = {
      id: `PAS-2026-${String(etat.passeports.length + 8).padStart(4, "0")}`,
      chambreId: chambre.id,
      etudiantId,
      dateAnalyse: aujourdhui(),
      caution,
      constats: analyserPhotos(chambre.id),
      statut: "ANALYSE",
      trace: [],
    };
    enregistrer(p, `QR de la chambre ${chambre.id} scanné, photos de sortie analysées (cv-diff-0.1)`);
    setZone(p.constats[0]?.zone ?? null);
  }

  function corriger(c: Constat, statut: "NOUVELLE" | "REJETE") {
    if (!passeport) return;
    enregistrer(
      { ...passeport, constats: passeport.constats.map((x) => (x.id === c.id ? { ...x, statut, corrigeParConcierge: true } : x)) },
      `Constat ${c.id} ${statut === "NOUVELLE" ? "confirmé" : "écarté"}`,
    );
  }

  const zones = passeport ? [...new Set(passeport.constats.map((c) => c.zone))] : [];
  const zoneActive = zone && zones.includes(zone) ? zone : zones[0];
  const aVerifier = passeport?.constats.filter((c) => c.statut === "A_VERIFIER").length ?? 0;

  return (
    <>
      <EnTetePage
        titre="Passeport de sortie"
        description="Scannez le QR de la chambre, choisissez l'attribution, comparez les photos d'entrée et de sortie, puis confirmez ou écartez chaque constat."
      />

      {envoye && (
        <Bandeau ton="success" titre="Proposition envoyée à la DSG" className="mb-6">
          {envoye} La place est libérée ; le gestionnaire décidera de la retenue sur caution.
        </Bandeau>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[320px_1fr]">
        <div className="space-y-6">
          <Card title="1. Scanner le QR">
            <form onSubmit={scanner} className="space-y-3">
              <div className="grid h-24 place-items-center rounded-field border border-dashed border-base-300 bg-base-200 text-base-content/50">
                <span className="flex items-center gap-2 text-xs">
                  <Icon name="camera" className="size-5" /> Lecteur caméra non branché
                </span>
              </div>
              <label className="input w-full">
                <Icon name="qr" className="size-4 opacity-50" />
                <input placeholder="Code sous le QR (ex. B2-104)" value={qr} onChange={(e) => setQr(e.target.value)} aria-invalid={!!erreurQr} />
              </label>
              {erreurQr && <p className="text-xs text-error">{erreurQr}</p>}
              <button className="btn btn-primary btn-sm w-full">Lire le QR</button>
            </form>
            {enCours.length > 0 && (
              <div className="mt-4 border-t border-base-300 pt-3 text-xs">
                <p className="mb-1 font-semibold text-base-content/70">Analyses en cours</p>
                {enCours.map((p) => (
                  <button
                    key={p.id}
                    className="link link-primary block"
                    onClick={() => {
                      setChambreId(p.chambreId);
                      setEtudiantId(p.etudiantId);
                      setQr(p.chambreId);
                    }}
                  >
                    {p.chambreId} · {nom(p.etudiantId)}
                  </button>
                ))}
              </div>
            )}
          </Card>

          {chambre && (
            <Card title="2. Sélectionner l'attribution" subtitle={`Chambre ${chambre.id} · ${chambre.type}`}>
              <ul className="space-y-2">
                {chambre.occupants.map((id) => (
                  <li key={id}>
                    <label className={`flex cursor-pointer items-center gap-3 rounded-field border p-3 text-sm ${id === etudiantId ? "border-primary bg-primary/5" : "border-base-300"}`}>
                      <input type="radio" className="radio radio-sm radio-primary" checked={id === etudiantId} onChange={() => setEtudiantId(id)} />
                      <span>
                        <span className="block font-medium">{nom(id)}</span>
                        <span className="font-mono text-xs text-base-content/60">{etat.etudiants.find((e) => e.id === id)?.matricule}</span>
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
              {etudiantId && !passeport && (
                <button className="btn btn-primary btn-sm mt-4 w-full" onClick={analyser}>
                  <Icon name="camera" className="size-4" /> Analyser les photos de sortie
                </button>
              )}
            </Card>
          )}
        </div>

        {!passeport ? (
          <div className="grid min-h-64 place-items-center rounded-box border border-dashed border-base-300 bg-base-100 p-8 text-center text-sm text-base-content/60">
            Les photos d&apos;entrée et de sortie s&apos;affichent ici après l&apos;analyse.
          </div>
        ) : (
          <div className="space-y-6">
            <Card
              title="3. Comparer les photos par zone"
              subtitle={`${passeport.id} · ${nom(passeport.etudiantId)}`}
              actions={
                <div role="tablist" className="tabs tabs-box tabs-sm">
                  {zones.map((z) => {
                    const doute = passeport.constats.some((c) => c.zone === z && c.statut === "A_VERIFIER");
                    return (
                      <button key={z} role="tab" aria-selected={z === zoneActive} className={`tab gap-1 ${z === zoneActive ? "tab-active" : ""}`} onClick={() => setZone(z)}>
                        {ZONES[z] ?? z}
                        {doute && <span className="size-1.5 rounded-full bg-warning" aria-label="à vérifier" />}
                      </button>
                    );
                  })}
                </div>
              }
            >
              {zoneActive && (
                <>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <figure>
                      <figcaption className="mb-1 text-xs font-semibold text-base-content/60">Entrée</figcaption>
                      <PhotoZone zone={zoneActive} constats={passeport.constats.filter((c) => c.zone === zoneActive)} cote="entree" />
                    </figure>
                    <figure>
                      <figcaption className="mb-1 text-xs font-semibold text-base-content/60">Sortie</figcaption>
                      <PhotoZone zone={zoneActive} constats={passeport.constats.filter((c) => c.zone === zoneActive)} cote="sortie" />
                    </figure>
                  </div>
                  <ul className="mt-4 divide-y divide-base-300 rounded-field border border-base-300">
                    {passeport.constats
                      .filter((c) => c.zone === zoneActive)
                      .map((c) => {
                        const [lib, ton] = LIBELLES_CONSTAT[c.statut];
                        const decidable = c.statut === "NOUVELLE" || c.statut === "A_VERIFIER" || c.statut === "REJETE";
                        return (
                          <li key={c.id} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
                            <span className="size-2.5 rounded-sm" style={{ background: COULEURS_STATUT[c.statut] }} aria-hidden="true" />
                            <div className="min-w-0 flex-1">
                              <p className="font-medium">
                                {LIBELLES_DEGAT[c.type]} · {LIBELLES_GRAVITE[c.gravite].toLowerCase()}{" "}
                                <span className={`badge badge-xs badge-soft ${ton}`}>{lib}</span>
                              </p>
                              <p className="text-xs text-base-content/60">
                                <span className="font-mono">{c.id}</span> · confiance {Math.round(c.confiance * 100)} % · barème{" "}
                                {montantConstat(c) ? formatFCFA(montantConstat(c)) : "non facturé"}
                              </p>
                            </div>
                            {decidable && (
                              <div className="flex gap-2">
                                {c.statut !== "REJETE" && (
                                  <button className="btn btn-xs btn-outline border-base-300" onClick={() => corriger(c, "REJETE")}>
                                    Écarter
                                  </button>
                                )}
                                {c.statut !== "NOUVELLE" && (
                                  <button className="btn btn-xs btn-primary" onClick={() => corriger(c, "NOUVELLE")}>
                                    Confirmer
                                  </button>
                                )}
                              </div>
                            )}
                          </li>
                        );
                      })}
                  </ul>
                </>
              )}
            </Card>

            <Card title="4. Envoyer la proposition">
              <dl className="grid gap-4 text-sm sm:grid-cols-3">
                <div>
                  <dt className="text-xs text-base-content/60">Caution versée</dt>
                  <dd className="font-semibold">{formatFCFA(passeport.caution)}</dd>
                </div>
                <div>
                  <dt className="text-xs text-base-content/60">Retenue proposée</dt>
                  <dd className="font-semibold text-error">{formatFCFA(retenueProposee(passeport))}</dd>
                </div>
                <div>
                  <dt className="text-xs text-base-content/60">Restitution estimée</dt>
                  <dd className="font-semibold text-success">{formatFCFA(passeport.caution - retenueProposee(passeport))}</dd>
                </div>
              </dl>
              {aVerifier > 0 && (
                <p className="mt-3 text-sm text-warning">
                  {aVerifier} constat(s) à vérifier : confirmez ou écartez-les avant l&apos;envoi.
                </p>
              )}
              <button
                className="btn btn-primary btn-sm mt-4"
                disabled={aVerifier > 0}
                onClick={() => {
                  dispatch({ type: "envoyerPasseport", passeportId: passeport.id, auteur });
                  setEnvoye(`Passeport ${passeport.id} de la chambre ${passeport.chambreId}.`);
                  setChambreId(null);
                  setEtudiantId(null);
                  setQr("");
                }}
              >
                Envoyer à la DSG et récupérer les clés
              </button>
            </Card>
          </div>
        )}
      </div>
    </>
  );
}
