"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import { Piece, QuitusBadge, StatutBadge } from "@/Component/Badge";
import Card from "@/Component/Card";
import Icon from "@/Component/Icon";
import Modal from "@/Component/Modal";
import { Demande, formatDate, formatFCFA, StatutDemande, TARIFS } from "@/lib/data";
import { useResiGest } from "@/lib/store";

const ONGLETS: { cle: string; libelle: string; statuts: StatutDemande[] | null }[] = [
  { cle: "instruire", libelle: "À instruire", statuts: ["soumise", "en_instruction"] },
  { cle: "validees", libelle: "Validées", statuts: ["validee"] },
  { cle: "attente", libelle: "Liste d'attente", statuts: ["liste_attente"] },
  { cle: "attribuees", libelle: "Attribuées", statuts: ["attribuee"] },
  { cle: "rejetees", libelle: "Rejetées", statuts: ["rejetee"] },
  { cle: "toutes", libelle: "Toutes", statuts: null },
];

export default function DemandesPage() {
  const { etat } = useResiGest();
  const [onglet, setOnglet] = useState("instruire");
  const [recherche, setRecherche] = useState("");
  const [selection, setSelection] = useState<string | null>(null);

  const etudiant = (id: string) => etat.etudiants.find((e) => e.id === id)!;

  const liste = useMemo(() => {
    const statuts = ONGLETS.find((o) => o.cle === onglet)?.statuts;
    const q = recherche.trim().toLowerCase();
    return etat.demandes
      .filter((d) => !statuts || statuts.includes(d.statut))
      .filter((d) => {
        if (!q) return true;
        const e = etat.etudiants.find((x) => x.id === d.etudiantId);
        return [d.id, e?.nom, e?.prenom, e?.matricule].some((v) => v?.toLowerCase().includes(q));
      })
      .sort((a, b) => a.dateDepot.localeCompare(b.dateDepot));
  }, [etat, onglet, recherche]);

  const compte = (statuts: StatutDemande[] | null) => etat.demandes.filter((d) => !statuts || statuts.includes(d.statut)).length;

  return (
    <>
      <EnTetePage titre="Demandes" description="Vérifiez les pièces de chaque dossier puis validez, mettez en liste d'attente ou rejetez la demande." />

      <Card>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div role="tablist" className="tabs tabs-box tabs-sm">
            {ONGLETS.map((o) => (
              <button key={o.cle} role="tab" className={`tab gap-1 ${onglet === o.cle ? "tab-active" : ""}`} onClick={() => setOnglet(o.cle)}>
                {o.libelle}
                <span className="text-xs opacity-60">{compte(o.statuts)}</span>
              </button>
            ))}
          </div>
          <label className="input input-sm w-full sm:w-64">
            <Icon name="search" className="size-4 opacity-50" />
            <input placeholder="Nom, matricule, n° demande" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
          </label>
        </div>

        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Demande</th>
                <th>Étudiant</th>
                <th>Chambre souhaitée</th>
                <th>Pièces</th>
                <th>Quitus</th>
                <th>Statut</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {liste.length === 0 && (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-base-content/60">
                    Aucune demande dans cette catégorie.
                  </td>
                </tr>
              )}
              {liste.map((d) => {
                const e = etudiant(d.etudiantId);
                const nbPieces = [d.pieces.autorisationAcces, d.pieces.copiePaiement, e.quitus === "valide"].filter(Boolean).length;
                return (
                  <tr key={d.id} className="hover:bg-base-200/60">
                    <td>
                      <p className="font-mono text-xs">{d.id}</p>
                      <p className="text-xs text-base-content/60">{formatDate(d.dateDepot)}</p>
                    </td>
                    <td>
                      <p className="font-medium">
                        {e.prenom} {e.nom}
                      </p>
                      <p className="text-xs text-base-content/60">
                        {e.matricule} · {e.sexe === "M" ? "Garçon" : "Fille"}
                      </p>
                    </td>
                    <td>
                      <span className="capitalize">{d.typeSouhaite}</span>
                      {d.reprise && <span className="badge badge-xs badge-soft badge-info ml-2">Renouvellement {d.chambreReprise ?? ""}</span>}
                    </td>
                    <td>
                      <span className={`font-medium tabular-nums ${nbPieces === 3 ? "text-success" : "text-error"}`}>{nbPieces}/3</span>
                    </td>
                    <td>
                      <QuitusBadge statut={e.quitus} />
                    </td>
                    <td>
                      <StatutBadge statut={d.statut} />
                      {d.chambreId && <p className="mt-1 text-xs text-base-content/60">{d.chambreId}</p>}
                    </td>
                    <td className="text-right">
                      <button className="btn btn-xs btn-primary btn-outline" onClick={() => setSelection(d.id)}>
                        {["soumise", "en_instruction", "liste_attente"].includes(d.statut) ? "Instruire" : "Consulter"}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      <DossierDemande demandeId={selection} onClose={() => setSelection(null)} />
    </>
  );
}

function DossierDemande({ demandeId, onClose }: { demandeId: string | null; onClose: () => void }) {
  const { etat, dispatch, session, ciblerDemande } = useResiGest();
  const [motif, setMotif] = useState("");
  const [erreur, setErreur] = useState("");
  const d: Demande | undefined = etat.demandes.find((x) => x.id === demandeId);
  const e = d ? etat.etudiants.find((x) => x.id === d.etudiantId) : undefined;
  const auteur = session?.nom ?? "Gestionnaire DSG";

  const fermer = () => {
    setMotif("");
    setErreur("");
    onClose();
  };

  if (!d || !e) return null;

  const quitusOk = e.quitus === "valide";
  const complet = d.pieces.autorisationAcces && d.pieces.copiePaiement && quitusOk;
  const decidable = ["soumise", "en_instruction", "liste_attente"].includes(d.statut);

  const decider = async (statut: StatutDemande) => {
    if ((statut === "rejetee" || statut === "liste_attente") && !motif.trim()) {
      setErreur("Indiquez un motif pour informer l'étudiant.");
      return;
    }
    if (await dispatch({ type: "decider", demandeId: d.id, statut, motif: motif.trim() || undefined, auteur })) {
      setMotif("");
      setErreur("");
    }
  };

  return (
    <Modal
      open={!!demandeId}
      onClose={fermer}
      title={
        <span className="flex items-center gap-3">
          Dossier {d.id} <StatutBadge statut={d.statut} />
        </span>
      }
      footer={
        decidable ? (
          <>
            {d.statut === "soumise" && (
              <button className="btn btn-ghost btn-sm mr-auto" onClick={() => dispatch({ type: "decider", demandeId: d.id, statut: "en_instruction", auteur })}>
                Prendre en charge
              </button>
            )}
            <button className="btn btn-error btn-outline btn-sm" onClick={() => decider("rejetee")}>
              Rejeter
            </button>
            {d.statut !== "liste_attente" && (
              <button className="btn btn-outline btn-sm" onClick={() => decider("liste_attente")}>
                Liste d&apos;attente
              </button>
            )}
            <button className="btn btn-primary btn-sm" disabled={!complet} onClick={() => decider("validee")} title={complet ? "" : "Pièces incomplètes"}>
              <Icon name="check" className="size-4" /> Valider la demande
            </button>
          </>
        ) : d.statut === "validee" ? (
          <Link href="/DSG/attribution" onClick={() => ciblerDemande(d.id)} className="btn btn-primary btn-sm">
            Attribuer une chambre <Icon name="arrow" className="size-4" />
          </Link>
        ) : (
          <button className="btn btn-sm" onClick={fermer}>
            Fermer
          </button>
        )
      }
    >
      <div className="grid gap-5 md:grid-cols-2">
        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-base-content/50">Étudiant</h4>
          <p className="font-medium">
            {e.prenom} {e.nom}
          </p>
          <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
            <dt className="text-base-content/60">Matricule</dt>
            <dd>{e.matricule}</dd>
            <dt className="text-base-content/60">Sexe</dt>
            <dd>{e.sexe === "M" ? "Masculin (B2 à B5)" : "Féminin (B10, B11)"}</dd>
            <dt className="text-base-content/60">Filière</dt>
            <dd>{e.filiere}</dd>
            <dt className="text-base-content/60">Contact</dt>
            <dd className="break-all">
              {e.email}
              <br />
              {e.telephone}
            </dd>
          </dl>
        </section>

        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-base-content/50">Demande</h4>
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
            <dt className="text-base-content/60">Type</dt>
            <dd>Chambre {d.typeSouhaite}</dd>
            <dt className="text-base-content/60">Déposée le</dt>
            <dd>{formatDate(d.dateDepot)}</dd>
            <dt className="text-base-content/60">Année</dt>
            <dd>{d.annee}</dd>
            <dt className="text-base-content/60">Renouvellement</dt>
            <dd>{d.reprise ? `Oui${d.chambreReprise ? ` (${d.chambreReprise})` : ""}` : "Non (nouvelle)"}</dd>
            <dt className="text-base-content/60">Caution</dt>
            <dd>{d.avecCaution ? formatFCFA(TARIFS.caution) : "Non demandée"}</dd>
            <dt className="text-base-content/60">Loyer semestriel</dt>
            <dd>{formatFCFA(TARIFS.loyer[d.typeSouhaite])}</dd>
            {d.chambreId && (
              <>
                <dt className="text-base-content/60">Chambre</dt>
                <dd className="font-medium">{d.chambreId}</dd>
              </>
            )}
          </dl>
          {d.commentaire && <p className="mt-3 rounded-lg bg-base-200 p-3 text-sm italic">« {d.commentaire} »</p>}
        </section>

        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-base-content/50">Pièces du dossier</h4>
          <ul className="space-y-2">
            <Piece ok={d.pieces.autorisationAcces} label="Autorisation d'accès (après inscription)" />
            <Piece ok={d.pieces.copiePaiement} label="Copie du paiement" />
            <Piece ok={quitusOk} label={`Quitus semestriel validé par la comptabilité${quitusOk ? "" : " (en attente)"}`} />
          </ul>
          {!complet && decidable && (
            <p className="mt-3 text-xs text-error">Dossier incomplet : la validation est bloquée tant que toutes les pièces ne sont pas fournies.</p>
          )}
        </section>

        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-base-content/50">Historique</h4>
          <ul className="timeline timeline-vertical timeline-compact -ml-2">
            {d.historique.map((h, i) => (
              <li key={i}>
                {i > 0 && <hr />}
                <div className="timeline-middle">
                  <span className="block size-2 rounded-full bg-primary" />
                </div>
                <div className="timeline-end mb-2 text-sm">
                  <p>{h.action}</p>
                  <p className="text-xs text-base-content/60">
                    {formatDate(h.date)} · {h.auteur}
                  </p>
                </div>
                {i < d.historique.length - 1 && <hr />}
              </li>
            ))}
          </ul>
        </section>
      </div>

      {decidable && (
        <label className="mt-5 block">
          <span className="mb-1 block text-sm font-medium">Motif / observation (obligatoire pour un rejet ou une mise en attente)</span>
          <textarea
            className={`textarea w-full ${erreur ? "textarea-error" : ""}`}
            rows={2}
            value={motif}
            onChange={(ev) => {
              setMotif(ev.target.value);
              setErreur("");
            }}
            placeholder="Ex. : pièce manquante, plus de chambre simple disponible…"
          />
          {erreur && <span className="mt-1 block text-xs text-error">{erreur}</span>}
        </label>
      )}
    </Modal>
  );
}
