"use client";

import { useState } from "react";
import Link from "next/link";
import { StatutBadge } from "@/Component/Badge";
import { Bandeau, Champ } from "@/Component/Card";
import Icon from "@/Component/Icon";
import Modal from "@/Component/Modal";
import TitreEcran from "@/Component/TitreEcran";
import { ANNEE_COURANTE, CAMPUS, Demande, formatDate } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

function BandeauStatut({ d }: { d: Demande }) {
  switch (d.statut) {
    case "soumise":
      return <Bandeau ton="info" titre="Dossier transmis à la DSG">Votre demande sera instruite par le gestionnaire des résidences.</Bandeau>;
    case "en_instruction":
      return <Bandeau ton="info" titre="Dossier en cours d'instruction">Le gestionnaire vérifie les pièces de votre dossier.</Bandeau>;
    case "validee":
      return (
        <Bandeau ton="info" titre="Dossier validé par la DSG">
          Votre demande a été validée. L&apos;attribution de votre chambre est en cours de traitement par le gestionnaire.
        </Bandeau>
      );
    case "liste_attente":
      return <Bandeau ton="warning" titre="Demande en liste d'attente">{d.motif}</Bandeau>;
    case "attribuee":
      return (
        <Bandeau ton="success" titre={`Chambre ${d.chambreId} attribuée`}>
          {d.clesRemises
            ? "Les clés vous ont été remises."
            : "Présentez-vous chez le concierge pour l'état des lieux d'entrée et la remise des clés."}
        </Bandeau>
      );
    case "rejetee":
      return <Bandeau ton="error" titre="Demande rejetée">{d.motif}</Bandeau>;
    case "annulee":
      return <Bandeau ton="warning" titre="Demande annulée">{d.motif ?? "Vous avez retiré cette demande."}</Bandeau>;
  }
}

/** Frise En attente → Validée → Attribuée. */
function Etapes({ d }: { d: Demande }) {
  const atteinte = { soumise: 0, en_instruction: 0, validee: 1, liste_attente: 0, rejetee: 0, annulee: 0, attribuee: 2 }[d.statut];
  const etapes = ["En attente", "Validée", "Attribuée"];
  const bloquee = d.statut === "rejetee" ? "Rejetée" : d.statut === "liste_attente" ? "Liste d'attente" : d.statut === "annulee" ? "Annulée" : null;
  return (
    <ol className="grid grid-cols-3 py-4">
      {etapes.map((e, i) => {
        const faite = i <= atteinte;
        const arret = bloquee && i === 1;
        return (
          <li key={e} className="relative flex flex-col items-center gap-1.5 text-center">
            {i > 0 && <span className={`absolute right-1/2 top-3.5 h-0.5 w-full ${faite ? "bg-primary" : "bg-base-300"}`} aria-hidden="true" />}
            <span
              className={`relative z-10 grid size-7 place-items-center rounded-full text-xs font-bold ${
                arret ? (d.statut === "rejetee" ? "bg-error text-error-content" : "bg-warning text-warning-content") : faite ? "bg-primary text-primary-content" : "border border-base-300 bg-base-100 text-base-content/50"
              }`}
            >
              {arret ? "!" : faite ? <Icon name="check" className="size-4" /> : i + 1}
            </span>
            <span className={`text-xs ${faite || arret ? "font-semibold" : "text-base-content/50"} ${i === atteinte && !bloquee ? "text-primary" : ""}`}>
              {arret ? bloquee : e}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export default function MaDemande() {
  const { etat, session, dispatch } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  const [annulation, setAnnulation] = useState(false);
  const [motif, setMotif] = useState("");
  if (!etu) return null;

  const demandes = etat.demandes.filter((d) => d.etudiantId === etu.id).sort((a, b) => b.dateDepot.localeCompare(a.dateDepot));
  const d = demandes.find((x) => x.annee === ANNEE_COURANTE) ?? demandes[0];

  return (
    <>
      <TitreEcran titre="Ma demande" droite={d?.annee ?? ANNEE_COURANTE} />

      {!d ? (
        <div className="rounded-box border border-base-300 bg-base-100 p-5 text-sm">
          <p className="font-semibold">Aucune demande pour {ANNEE_COURANTE}</p>
          <p className="mt-1 text-base-content/70">
            {etu.quitus === "valide"
              ? "Votre quitus est validé : vous pouvez déposer une demande de logement."
              : "Le dépôt d'une demande est possible après validation de votre quitus par la comptabilité."}
          </p>
        </div>
      ) : (
        <>
          <BandeauStatut d={d} />
          <section className="mt-4 rounded-box border border-base-300 bg-base-100 p-4">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-xs text-base-content/60">Référence de dossier</p>
                <p className="font-mono text-base font-bold">{d.id}</p>
              </div>
              <StatutBadge statut={d.statut} />
            </div>
            <Etapes d={d} />
            <dl className="grid grid-cols-2 gap-4 border-t border-base-300 pt-4">
              <Champ label="Type souhaité">Chambre {d.typeSouhaite}</Champ>
              <Champ label="Campus">{CAMPUS}</Champ>
              <Champ label="Date de dépôt">{formatDate(d.dateDepot)}</Champ>
              <Champ label="Renouvellement">{d.reprise ? `Oui${d.chambreReprise ? ` (${d.chambreReprise})` : ""}` : "Non (nouvelle)"}</Champ>
              <Champ label="Caution">{d.avecCaution ? "Incluse" : "Non"}</Champ>
              {d.chambreId && <Champ label="Chambre attribuée">{d.chambreId}</Champ>}
            </dl>
            <details className="mt-4 border-t border-base-300 pt-3 text-sm">
              <summary className="cursor-pointer text-xs font-semibold text-base-content/70">Historique du dossier</summary>
              <ul className="mt-2 space-y-2">
                {d.historique.map((h, i) => (
                  <li key={i}>
                    <p>{h.action}</p>
                    <p className="text-xs text-base-content/60">{formatDate(h.date)}</p>
                  </li>
                ))}
              </ul>
            </details>
          </section>

          {["soumise", "en_instruction", "liste_attente"].includes(d.statut) && !d.chambreId && (
            <button className="btn btn-outline btn-error btn-sm mt-3" onClick={() => setAnnulation(true)}>
              Annuler ma demande
            </button>
          )}

          {annulation && (
            <Modal
              open
              onClose={() => {
                setAnnulation(false);
                setMotif("");
              }}
              title={`Annuler la demande ${d.id}`}
              footer={
                <>
                  <button
                    className="btn btn-sm btn-ghost"
                    onClick={() => {
                      setAnnulation(false);
                      setMotif("");
                    }}
                  >
                    Conserver ma demande
                  </button>
                  <button
                    className="btn btn-sm btn-error"
                    onClick={async () => {
                      if (await dispatch({ type: "annulerDemande", demandeId: d.id, motif: motif.trim() || undefined })) {
                        setAnnulation(false);
                        setMotif("");
                      }
                    }}
                  >
                    Confirmer l&apos;annulation
                  </button>
                </>
              }
            >
              <p className="text-sm text-base-content/70">
                Cette action est définitive : votre demande sera retirée du circuit d&apos;attribution et ne pourra plus être traitée.
              </p>
              <label className="mt-4 block">
                <span className="mb-1 block text-sm font-medium">Motif (facultatif)</span>
                <textarea
                  className="textarea w-full"
                  rows={3}
                  value={motif}
                  onChange={(e) => setMotif(e.target.value)}
                  placeholder="Motif (facultatif)"
                />
              </label>
            </Modal>
          )}
        </>
      )}

      <Link href="/Etudiants/demande" className="btn btn-primary mt-4 w-full">
        <Icon name="plus" className="size-4" /> Déposer une nouvelle demande
      </Link>
    </>
  );
}
