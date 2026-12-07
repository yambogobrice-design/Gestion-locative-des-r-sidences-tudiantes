"use client";

import React, { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card, { Bandeau } from "@/Component/Card";
import Icon from "@/Component/Icon";
import {
  Constat,
  formatFCFA,
  LIBELLES_CONSTAT,
  LIBELLES_DEGAT,
  LIBELLES_GRAVITE,
  montantConstat,
  nomComplet,
  retenueProposee,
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

/** Paire de photos d'une zone, gardée dans le navigateur : le serveur ne conserve pas les photos. */
type PaireLocale = { zone: string; entree: string; sortie: string };

/**
 * Illustration d'une zone, affichée quand les photos ne sont plus dans le navigateur
 * (page rechargée) : les dégradations sont dessinées aux positions renvoyées par l'analyse.
 */
function PhotoZone({ zone, constats, cote }: { zone: string; constats: Constat[]; cote: "entree" | "sortie" }) {
  const visibles = constats.filter((c) => c.bbox && (cote === "sortie" || c.statut === "PREEXISTANT"));
  return (
    <svg viewBox="0 0 100 70" className="w-full rounded-field border border-base-300 bg-[#efe6d8]" role="img" aria-label={`Illustration ${cote === "entree" ? "d'entrée" : "de sortie"} · ${ZONES[zone] ?? zone}`}>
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
        const b = c.bbox!;
        const x = b.x * 100;
        const y = b.y * 70;
        const l = b.l * 100;
        const h = b.h * 70;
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

/** Photo prise par le concierge ; sur la sortie, chaque constat est encadré à sa position. */
function PhotoReelle({ src, constats, cote, zone }: { src: string; constats: Constat[]; cote: "entree" | "sortie"; zone: string }) {
  return (
    <div className="relative overflow-hidden rounded-field border border-base-300">
      {/* Photo locale (adresse blob:) : l'optimisation d'image de Next.js ne s'applique pas. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={`Photo ${cote === "entree" ? "d'entrée" : "de sortie"} · ${ZONES[zone] ?? zone}`} className="block w-full" />
      {cote === "sortie" &&
        constats
          .filter((c) => c.bbox)
          .map((c) => (
            <span
              key={c.id}
              title={c.id}
              className="absolute border-2"
              style={{
                left: `${c.bbox!.x * 100}%`,
                top: `${c.bbox!.y * 100}%`,
                width: `${c.bbox!.l * 100}%`,
                height: `${c.bbox!.h * 100}%`,
                borderColor: COULEURS_STATUT[c.statut],
                borderStyle: c.statut === "REJETE" ? "dashed" : "solid",
              }}
            />
          ))}
    </div>
  );
}

/**
 * Réduit une photo de téléphone (souvent plus de 8 Mo, limite de l'API) en JPEG de 2000 px au plus :
 * l'envoi est plus rapide et reste accepté. Si le navigateur ne sait pas la décoder, l'original part tel quel.
 */
async function reduirePhoto(photo: File): Promise<Blob> {
  try {
    const image = await createImageBitmap(photo);
    const echelle = Math.min(1, 2000 / Math.max(image.width, image.height));
    const toile = document.createElement("canvas");
    toile.width = Math.round(image.width * echelle);
    toile.height = Math.round(image.height * echelle);
    toile.getContext("2d")!.drawImage(image, 0, 0, toile.width, toile.height);
    image.close();
    const jpeg = await new Promise<Blob | null>((ok) => toile.toBlob(ok, "image/jpeg", 0.9));
    return jpeg ?? photo;
  } catch {
    return photo;
  }
}

/** Envoi des paires de photos (entrée du dossier de la chambre, sortie prise sur place), zone par zone. */
function EnvoiPhotos({ attributionUuid, onAnalyse }: { attributionUuid: string; onAnalyse: (paires: PaireLocale[]) => void }) {
  const { dispatch } = useResiGest();
  type Ligne = { cle: number; zone: string; entree: File | null; sortie: File | null };
  const [lignes, setLignes] = useState<Ligne[]>([{ cle: 0, zone: "mur_lit", entree: null, sortie: null }]);
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);

  const modifier = (cle: number, maj: Partial<Ligne>) => {
    setLignes((ls) => ls.map((l) => (l.cle === cle ? { ...l, ...maj } : l)));
    setErreur("");
  };

  async function analyser() {
    if (lignes.some((l) => !l.entree || !l.sortie)) return setErreur("Ajoutez la photo d'entrée et la photo de sortie de chaque zone.");
    setEnvoi(true);
    const formulaire = new FormData();
    for (const l of lignes) {
      formulaire.append("zones", l.zone);
      formulaire.append("photos_entree", await reduirePhoto(l.entree!), "entree.jpg");
      formulaire.append("photos_sortie", await reduirePhoto(l.sortie!), "sortie.jpg");
    }
    const ok = await dispatch({ type: "analyserPasseport", attributionUuid, formulaire });
    setEnvoi(false);
    if (ok) onAnalyse(lignes.map((l) => ({ zone: l.zone, entree: URL.createObjectURL(l.entree!), sortie: URL.createObjectURL(l.sortie!) })));
  }

  return (
    <div className="mt-4 space-y-3 border-t border-base-300 pt-4">
      <p className="text-xs text-base-content/70">Photo d&apos;entrée (dossier de la chambre) et photo de sortie, prises sous le même angle.</p>
      {lignes.map((l) => (
        <div key={l.cle} className="space-y-2 rounded-field border border-base-300 p-2">
          <div className="flex items-center gap-2">
            <select className="select select-sm flex-1" value={l.zone} onChange={(e) => modifier(l.cle, { zone: e.target.value })} aria-label="Zone photographiée">
              {Object.entries(ZONES).map(([code, libelle]) => (
                <option key={code} value={code}>
                  {libelle}
                </option>
              ))}
            </select>
            {lignes.length > 1 && (
              <button className="btn btn-ghost btn-xs btn-square" aria-label="Retirer la zone" onClick={() => setLignes((ls) => ls.filter((x) => x.cle !== l.cle))}>
                <Icon name="x" className="size-3.5" />
              </button>
            )}
          </div>
          {(["entree", "sortie"] as const).map((cote) => (
            <label key={cote} className="block text-xs">
              <span className="mb-0.5 block font-semibold">{cote === "entree" ? "Photo d'entrée" : "Photo de sortie"}</span>
              <input
                type="file"
                accept="image/*"
                className="file-input file-input-xs w-full"
                onChange={(e) => modifier(l.cle, { [cote]: e.target.files?.[0] ?? null })}
              />
            </label>
          ))}
        </div>
      ))}
      {lignes.length < 12 && (
        <button
          className="btn btn-ghost btn-xs"
          onClick={() => setLignes((ls) => [...ls, { cle: Math.max(...ls.map((x) => x.cle)) + 1, zone: "porte", entree: null, sortie: null }])}
        >
          <Icon name="plus" className="size-3.5" /> Ajouter une zone
        </button>
      )}
      {erreur && <p className="text-xs text-error">{erreur}</p>}
      <button className="btn btn-primary btn-sm w-full" disabled={envoi} onClick={analyser}>
        {envoi ? (
          <>
            <span className="loading loading-spinner loading-sm" /> Analyse en cours…
          </>
        ) : (
          <>
            <Icon name="camera" className="size-4" /> Analyser les photos
          </>
        )}
      </button>
    </div>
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
  const [photos, setPhotos] = useState<Record<string, PaireLocale[]>>({});
  const [aEcarter, setAEcarter] = useState<string | null>(null);
  const [motifEcart, setMotifEcart] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [reprise, setReprise] = useState<{ motif: string } | null>(null);

  const chambre = etat.chambres.find((c) => c.id === chambreId);
  const attribution = etat.attributions.find((a) => a.chambreId === chambreId && a.etudiantId === etudiantId && !a.sortieConstatee);
  const passeport = etat.passeports.find((p) => p.chambreId === chambreId && p.etudiantId === etudiantId && p.statut === "ANALYSE");
  const enCours = etat.passeports.filter((p) => p.statut === "ANALYSE");
  // Étudiants en chambre (clés remises, sortie non constatée) : sélection directe
  // sans QR, le dossier reste consultable par la conciergerie pendant l'occupation.
  const residents = etat.attributions.filter((a) => !a.sortieConstatee && a.clesRemises);
  const nom = (id: string) => nomComplet(etat.etudiants.find((e) => e.id === id));
  const paires = passeport?.attributionUuid ? photos[passeport.attributionUuid] : undefined;

  function scanner(e: React.FormEvent) {
    e.preventDefault();
    // Le QR collé sur la porte contient « RESIGEST:<chambre> » ; le code imprimé dessous est accepté aussi,
    // quelle que soit sa saisie : « B10-103 », « b10 103 », « B10103 », ou le seul numéro s'il est unique.
    const compact = (s: string) => s.toUpperCase().replace(/^\s*RESIGEST:/, "").replace(/[^A-Z0-9]/g, "");
    const code = compact(qr);
    const exactes = etat.chambres.filter((x) => compact(x.id) === code);
    const parNumero = etat.chambres.filter((x) => compact(x.numero) === code);
    const trouvees = exactes.length > 0 ? exactes : parNumero;
    const occupees = etat.chambres.filter((x) => x.occupants.length > 0).map((x) => x.id);
    if (trouvees.length > 1) return setErreurQr(`Plusieurs chambres portent le numéro ${qr.trim()} : précisez le bâtiment (ex. ${trouvees[0].id}).`);
    const c = trouvees[0];
    if (!c)
      return setErreurQr(
        `QR inconnu : vérifiez le code de la chambre.${occupees.length ? ` Chambres occupées : ${occupees.join(", ")}.` : ""}`,
      );
    if (c.occupants.length === 0)
      return setErreurQr(`La chambre ${c.id} n'a aucune attribution active.${occupees.length ? ` Chambres occupées : ${occupees.join(", ")}.` : ""}`);
    setErreurQr("");
    setEnvoye(null);
    setChambreId(c.id);
    setEtudiantId(c.occupants.length === 1 ? c.occupants[0] : null);
    setZone(null);
    setReprise(null);
  }

  async function reprendrePhotos() {
    if (!passeport || !reprise) return;
    setEnvoi(true);
    const ok = await dispatch({ type: "reprendrePhotos", passeportId: passeport.id, motif: reprise.motif.trim() || undefined });
    setEnvoi(false);
    if (!ok) return;
    // L'analyse close disparaît : le formulaire d'envoi des photos réapparaît pour cette attribution.
    setPhotos((ph) => {
      const reste = { ...ph };
      delete reste[passeport.attributionUuid ?? ""];
      return reste;
    });
    setReprise(null);
    setZone(null);
  }

  async function corriger(c: Constat, decision: "CONFIRMER" | "ECARTER", motif?: string) {
    if (!passeport) return;
    const ok = await dispatch({ type: "corrigerConstat", passeportId: passeport.id, constatId: c.id, decision, motif });
    if (ok) {
      setAEcarter(null);
      setMotifEcart("");
    }
  }

  const zonesAControler = (passeport?.pointsAVerifier ?? []).filter((p) => p.niveau === "ZONE");
  const zones = passeport ? [...new Set([...(paires ?? []).map((p) => p.zone), ...passeport.constats.map((c) => c.zone), ...zonesAControler.map((p) => p.zone)])] : [];
  const zoneActive = zone && zones.includes(zone) ? zone : zones[0];
  const aVerifier = (passeport?.constats.filter((c) => c.statut === "A_VERIFIER").length ?? 0) + zonesAControler.length;
  const paireActive = paires?.find((p) => p.zone === zoneActive);
  const constatsZone = passeport?.constats.filter((c) => c.zone === zoneActive) ?? [];
  // Total du barème avant plafonnement : la retenue ne peut pas dépasser la caution versée.
  const degats = passeport?.constats.reduce((s, c) => s + montantConstat(c), 0) ?? 0;

  return (
    <>
      <EnTetePage
        titre="Passeport de sortie"
        description="Scannez le QR de la chambre, choisissez l'attribution, envoyez les photos d'entrée et de sortie, puis confirmez ou écartez chaque constat."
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
                <input placeholder="Code sous le QR (ex. B10-103)" value={qr} onChange={(e) => setQr(e.target.value)} aria-invalid={!!erreurQr} />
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
                      setEnvoye(null);
                      setReprise(null);
                    }}
                  >
                    {p.chambreId} · {nom(p.etudiantId)}
                  </button>
                ))}
              </div>
            )}
          </Card>

          <Card title="Ou choisir un résident" subtitle="Dossiers en cours à la conciergerie">
            {residents.length === 0 ? (
              <p className="text-xs text-base-content/60">Aucun étudiant en chambre.</p>
            ) : (
              <ul className="space-y-1">
                {residents.map((a) => (
                  <li key={a.uuid}>
                    <button
                      className="link link-primary text-sm"
                      onClick={() => {
                        setChambreId(a.chambreId);
                        setEtudiantId(a.etudiantId);
                        setQr("");
                        setEnvoye(null);
                        setReprise(null);
                      }}
                    >
                      {a.chambreId} · {nom(a.etudiantId)}
                    </button>
                  </li>
                ))}
              </ul>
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
              {attribution && !passeport && (
                <EnvoiPhotos key={attribution.uuid} attributionUuid={attribution.uuid} onAnalyse={(p) => setPhotos((ph) => ({ ...ph, [attribution.uuid]: p }))} />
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
            {zonesAControler.length > 0 && (
              <Bandeau ton="warning" titre="Contrôle sur place nécessaire">
                <ul className="mt-1 space-y-2">
                  {zonesAControler.map((z) => (
                    <li key={`${z.zone}-${z.paire}`} className="flex flex-wrap items-center justify-between gap-2">
                      <span>
                        {ZONES[z.zone] ?? z.zone} : {z.detail}
                      </span>
                      <button
                        className="btn btn-xs btn-outline"
                        onClick={() =>
                          dispatch({ type: "verifierZone", passeportId: passeport.id, zone: z.zone, paire: z.paire ?? 0, motif: "Zone contrôlée sur place par le concierge" })
                        }
                      >
                        Zone contrôlée sur place
                      </button>
                    </li>
                  ))}
                </ul>
              </Bandeau>
            )}

            <Card
              title="3. Comparer les photos par zone"
              subtitle={`${passeport.id} · ${nom(passeport.etudiantId)}`}
              actions={
                <div role="tablist" className="tabs tabs-box tabs-sm">
                  {zones.map((z) => {
                    const doute = passeport.constats.some((c) => c.zone === z && c.statut === "A_VERIFIER") || zonesAControler.some((p) => p.zone === z);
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
              {!zoneActive ? (
                <p className="text-sm text-base-content/60">Aucune dégradation relevée sur les photos.</p>
              ) : (
                <>
                  <div className="grid gap-4 sm:grid-cols-2">
                    {(["entree", "sortie"] as const).map((cote) => (
                      <figure key={cote}>
                        <figcaption className="mb-1 text-xs font-semibold text-base-content/60">{cote === "entree" ? "Entrée" : "Sortie"}</figcaption>
                        {paireActive ? (
                          <PhotoReelle src={paireActive[cote]} zone={zoneActive} cote={cote} constats={constatsZone} />
                        ) : (
                          <PhotoZone zone={zoneActive} cote={cote} constats={constatsZone} />
                        )}
                      </figure>
                    ))}
                  </div>
                  {!paireActive && (
                    <p className="mt-2 text-xs text-base-content/50">Illustration : le serveur ne conserve pas les photos après l&apos;analyse.</p>
                  )}
                  <ul className="mt-4 divide-y divide-base-300 rounded-field border border-base-300">
                    {constatsZone.length === 0 && <li className="px-3 py-2 text-sm text-base-content/60">Aucune dégradation relevée sur cette zone.</li>}
                    {constatsZone.map((c) => {
                      const [lib, ton] = LIBELLES_CONSTAT[c.statut];
                      const decidable = c.statut === "NOUVELLE" || c.statut === "A_VERIFIER" || c.statut === "REJETE";
                      return (
                        <li key={c.id} className="px-3 py-2 text-sm">
                          <div className="flex flex-wrap items-center gap-3">
                            <span className="size-2.5 rounded-sm" style={{ background: COULEURS_STATUT[c.statut] }} aria-hidden="true" />
                            <div className="min-w-0 flex-1">
                              <p className="font-medium">
                                {LIBELLES_DEGAT[c.type]} · {LIBELLES_GRAVITE[c.gravite].toLowerCase()}{" "}
                                <span className={`badge badge-xs badge-soft ${ton}`}>{lib}</span>
                              </p>
                              <p className="text-xs text-base-content/60">
                                <span className="font-mono">{c.id}</span> · confiance {Math.round(c.confiance * 100)} % · barème{" "}
                                {montantConstat(c) ? formatFCFA(montantConstat(c)) : "non facturé"}
                                {c.motif && ` · ${c.motif}`}
                              </p>
                            </div>
                            {decidable && aEcarter !== c.id && (
                              <div className="flex gap-2">
                                {c.statut !== "REJETE" && (
                                  <button className="btn btn-xs btn-outline border-base-300" onClick={() => setAEcarter(c.id)}>
                                    Écarter
                                  </button>
                                )}
                                {c.statut !== "NOUVELLE" && (
                                  <button className="btn btn-xs btn-primary" onClick={() => corriger(c, "CONFIRMER")}>
                                    Confirmer
                                  </button>
                                )}
                              </div>
                            )}
                          </div>
                          {aEcarter === c.id && (
                            <form
                              className="mt-2 flex flex-wrap items-center gap-2"
                              onSubmit={(e) => {
                                e.preventDefault();
                                if (motifEcart.trim()) corriger(c, "ECARTER", motifEcart.trim());
                              }}
                            >
                              <input
                                autoFocus
                                className="input input-xs min-w-48 flex-1"
                                placeholder="Motif (ex. reflet sur la peinture)"
                                aria-label="Motif de l'écart"
                                value={motifEcart}
                                onChange={(e) => setMotifEcart(e.target.value)}
                              />
                              <button className="btn btn-xs btn-primary" disabled={!motifEcart.trim()}>
                                Écarter le constat
                              </button>
                              <button
                                type="button"
                                className="btn btn-xs btn-ghost"
                                onClick={() => {
                                  setAEcarter(null);
                                  setMotifEcart("");
                                }}
                              >
                                Annuler
                              </button>
                            </form>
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
                  <dd className="font-semibold text-success">{formatFCFA(Math.max(passeport.caution - retenueProposee(passeport), 0))}</dd>
                </div>
              </dl>
              {degats > passeport.caution && (
                <p className="mt-3 text-sm text-warning">
                  Dégâts relevés : {formatFCFA(degats)}.{" "}
                  {passeport.caution === 0
                    ? "Aucune caution n'a été versée pour cette attribution : rien ne peut être retenu."
                    : "Le total dépasse la caution versée : la retenue est plafonnée."}{" "}
                  La DSG en sera informée avec la proposition.
                </p>
              )}
              {aVerifier > 0 && <p className="mt-3 text-sm text-warning">{aVerifier} point(s) à vérifier : traitez-les avant l&apos;envoi.</p>}
              <button
                className="btn btn-primary btn-sm mt-4"
                disabled={aVerifier > 0 || envoi}
                onClick={async () => {
                  setEnvoi(true);
                  const ok = await dispatch({ type: "envoyerPasseport", passeportId: passeport.id, auteur });
                  setEnvoi(false);
                  if (!ok) return;
                  setEnvoye(`Passeport ${passeport.id} de la chambre ${passeport.chambreId}.`);
                  setChambreId(null);
                  setEtudiantId(null);
                  setQr("");
                }}
              >
                {envoi ? <span className="loading loading-spinner loading-sm" /> : "Envoyer à la DSG et récupérer les clés"}
              </button>
              {!reprise ? (
                <button className="btn btn-outline btn-sm ml-2 mt-4 border-base-300" disabled={envoi} onClick={() => setReprise({ motif: "" })}>
                  <Icon name="camera" className="size-4" /> Reprendre les photos
                </button>
              ) : (
                <form
                  className="mt-4 space-y-2 rounded-field border border-base-300 p-3"
                  onSubmit={(e) => {
                    e.preventDefault();
                    reprendrePhotos();
                  }}
                >
                  <p className="text-sm">Cette analyse sera abandonnée (elle reste dans l&apos;historique) et vous pourrez envoyer de nouvelles photos.</p>
                  <input
                    autoFocus
                    className="input input-sm w-full"
                    placeholder="Motif (facultatif, ex. photo de sortie floue)"
                    aria-label="Motif de la reprise des photos"
                    value={reprise.motif}
                    onChange={(e) => setReprise({ motif: e.target.value })}
                  />
                  <div className="flex gap-2">
                    <button className="btn btn-primary btn-xs" disabled={envoi}>
                      Confirmer la reprise
                    </button>
                    <button type="button" className="btn btn-ghost btn-xs" onClick={() => setReprise(null)}>
                      Annuler
                    </button>
                  </div>
                </form>
              )}
            </Card>
          </div>
        )}
      </div>
    </>
  );
}
