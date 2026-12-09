"use client";

import { useEffect, useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import { QuitusBadge } from "@/Component/Badge";
import Card, { StatCard } from "@/Component/Card";
import Modal from "@/Component/Modal";
import { imageAutorisee } from "@/lib/api";
import { Etudiant, formatDate, formatFCFA, MONTANT_QUITUS, montantVerse, nomComplet, resteAPayer } from "@/lib/data";
import { useResiGest } from "@/lib/store";

/** Reste dû sur le versement semestriel : montant attendu moins le montant retrouvé sur le relevé. */
function resteDu(e: Etudiant) {
  return Math.max(0, MONTANT_QUITUS - (e.quitusInfo?.montantRapproche ?? 0));
}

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

/** Validation des quitus de début de semestre (US06, parcours corrigé). */
export default function ValidationQuitus() {
  const { etat, dispatch } = useResiGest();
  const [onglet, setOnglet] = useState<"attente" | "traites">("attente");
  const [refus, setRefus] = useState<Etudiant | null>(null);
  const [preuve, setPreuve] = useState<Etudiant | null>(null);
  const [motif, setMotif] = useState("");
  const [erreur, setErreur] = useState("");

  const enAttente = etat.etudiants.filter((e) => e.quitus === "soumis");
  const traites = etat.etudiants.filter((e) => (e.quitus === "valide" || e.quitus === "rejete") && e.quitusInfo);
  const liste = onglet === "attente" ? enAttente : traites;
  const ecarts = enAttente.filter((e) => resteDu(e) > 0 || e.quitusInfo?.montantRapproche !== e.quitusInfo?.montantDeclare).length;
  const encaisse = etat.paiements.reduce((s, p) => s + montantVerse(p), 0);
  const du = etat.paiements.reduce((s, p) => s + resteAPayer(p), 0);

  const fermerRefus = () => {
    setRefus(null);
    setMotif("");
    setErreur("");
  };

  return (
    <>
      <EnTetePage
        titre="Validation des quitus"
        description={`Rapprochez le versement déclaré du relevé bancaire. Versement semestriel attendu : ${formatFCFA(MONTANT_QUITUS)} (montant fictif).`}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Quitus à valider" value={enAttente.length} icon="file" tone="warning" hint="Envoyés par les étudiants" />
        <StatCard label="Écarts de rapprochement" value={ecarts} icon="alert" tone="error" hint="Montant rapproché différent" />
        <StatCard label="Loyers encaissés" value={formatFCFA(encaisse)} icon="wallet" tone="success" />
        <StatCard label="Reste à percevoir" value={formatFCFA(du)} icon="clock" tone="info" />
      </div>

      <Card
        flush
        className="mt-6"
        title="Quitus"
        actions={
          <div role="tablist" className="tabs tabs-box tabs-sm">
            <button role="tab" aria-selected={onglet === "attente"} className={`tab ${onglet === "attente" ? "tab-active" : ""}`} onClick={() => setOnglet("attente")}>
              En attente ({enAttente.length})
            </button>
            <button role="tab" aria-selected={onglet === "traites"} className={`tab ${onglet === "traites" ? "tab-active" : ""}`} onClick={() => setOnglet("traites")}>
              Traités
            </button>
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead className="bg-base-200/60">
              <tr>
                <th>Étudiant</th>
                <th>Semestre</th>
                <th>Référence</th>
                <th className="text-right">Déclaré</th>
                <th className="text-right">Versement rapproché</th>
                <th className="text-right">Reste dû</th>
                <th>Preuve</th>
                <th>{onglet === "attente" ? "" : "Décision"}</th>
              </tr>
            </thead>
            <tbody>
              {liste.length === 0 && (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-base-content/60">
                    {onglet === "attente" ? "Aucun quitus en attente." : "Aucun quitus traité."}
                  </td>
                </tr>
              )}
              {liste.map((e) => {
                const q = e.quitusInfo!;
                const reste = resteDu(e);
                const ecart = q.montantRapproche !== q.montantDeclare;
                return (
                  <tr key={e.id}>
                    <td>
                      <p className="font-medium">{nomComplet(e)}</p>
                      <p className="font-mono text-xs text-base-content/60">{e.matricule}</p>
                    </td>
                    <td>{q.semestre}</td>
                    <td>
                      <p className="font-mono text-xs">{q.reference}</p>
                      <p className="text-xs text-base-content/60">envoyé le {formatDate(q.dateEnvoi)}</p>
                    </td>
                    <td className="text-right tabular-nums">{formatFCFA(q.montantDeclare)}</td>
                    <td className="text-right tabular-nums">
                      {q.montantRapproche !== undefined ? formatFCFA(q.montantRapproche) : "Non retrouvé"}
                      {ecart && <span className="badge badge-xs badge-soft badge-error ml-2">Écart</span>}
                    </td>
                    <td className={`text-right font-semibold tabular-nums ${reste ? "text-error" : "text-success"}`}>{formatFCFA(reste)}</td>
                    <td>
                      {q.preuveDisponible ? (
                        <button className="btn btn-xs btn-outline" onClick={() => setPreuve(e)}>
                          Voir la preuve
                        </button>
                      ) : (
                        <span className="text-xs text-base-content/40">—</span>
                      )}
                    </td>
                    <td className="text-right">
                      {onglet === "attente" ? (
                        <div className="flex justify-end gap-2">
                          <button className="btn btn-xs btn-outline btn-error" onClick={() => setRefus(e)}>
                            Refuser
                          </button>
                          <button
                            className="btn btn-xs btn-primary"
                            disabled={reste > 0}
                            title={reste > 0 ? "Le versement rapproché ne couvre pas le montant attendu" : ""}
                            onClick={() => dispatch({ type: "deciderQuitus", etudiantId: e.id, valide: true })}
                          >
                            Valider
                          </button>
                        </div>
                      ) : (
                        <div>
                          <QuitusBadge statut={e.quitus} />
                          {q.motif && <p className="mt-1 max-w-48 text-left text-xs text-base-content/60">{q.motif}</p>}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      {refus && (
        <Modal
          open
          onClose={fermerRefus}
          title={`Refuser le quitus de ${nomComplet(refus)}`}
          footer={
            <>
              <button className="btn btn-sm btn-ghost" onClick={fermerRefus}>
                Annuler
              </button>
              <button
                className="btn btn-sm btn-error"
                onClick={async () => {
                  if (!motif.trim()) return setErreur("Le motif est communiqué à l'étudiant : il est obligatoire.");
                  if (await dispatch({ type: "deciderQuitus", etudiantId: refus.id, valide: false, motif: motif.trim() })) fermerRefus();
                }}
              >
                Refuser le quitus
              </button>
            </>
          }
        >
          <p className="text-sm text-base-content/70">
            Reste dû : <strong>{formatFCFA(resteDu(refus))}</strong>. L&apos;étudiant pourra corriger et renvoyer son quitus.
          </p>
          <label className="mt-4 block">
            <span className="mb-1 block text-sm font-medium">Motif du refus</span>
            <textarea
              className={`textarea w-full ${erreur ? "textarea-error" : ""}`}
              rows={3}
              value={motif}
              onChange={(e) => {
                setMotif(e.target.value);
                setErreur("");
              }}
              placeholder="Ex. versement partiel : 450 000 FCFA retrouvés sur le relevé"
            />
            {erreur && <span className="mt-1 block text-xs text-error">{erreur}</span>}
          </label>
        </Modal>
      )}

      {preuve && (
        <Modal open={!!preuve} onClose={() => setPreuve(null)} title={`Preuve de paiement — ${preuve ? nomComplet(preuve) : ""}`}>
          <ApercuPreuve uuid={preuve?.quitusInfo?.uuid ?? ""} />
        </Modal>
      )}
    </>
  );
}
