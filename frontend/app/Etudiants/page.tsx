"use client";

import Link from "next/link";
import { EnTetePage } from "@/Component/AppShell";
import { QuitusBadge, StatutBadge } from "@/Component/Badge";
import Card from "@/Component/Card";
import { formatDate, formatFCFA } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

export default function EspaceEtudiant() {
  const { etat, session } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  if (!etu) return null;

  const demandes = etat.demandes.filter((d) => d.etudiantId === etu.id).sort((a, b) => b.dateDepot.localeCompare(a.dateDepot));
  const derniere = demandes[0];
  const paiements = etat.paiements.filter((p) => p.etudiantId === etu.id);

  return (
    <>
      <EnTetePage titre={`Bonjour ${etu.prenom}`} description={`${etu.matricule} · ${etu.filiere}`} />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Quitus du semestre">
          <QuitusBadge statut={etu.quitus} />
          <p className="mt-3 text-sm text-base-content/70">
            {etu.quitus === "valide"
              ? "Votre versement semestriel est validé par la comptabilité. Vous pouvez déposer une demande de chambre."
              : etu.quitus === "soumis"
                ? "Votre quitus est en cours de vérification par la comptabilité."
                : "Remplissez votre quitus pour faire valider votre versement semestriel."}
          </p>
          {etu.quitus !== "valide" && etu.quitus !== "soumis" && (
            <Link href="/Etudiants/verification" className="btn btn-primary btn-sm mt-4">
              Remplir mon quitus
            </Link>
          )}
        </Card>

        <Card title="Ma demande de chambre" className="lg:col-span-2">
          {!derniere ? (
            <div>
              <p className="text-sm text-base-content/70">Vous n&apos;avez pas encore déposé de demande.</p>
              <Link href="/Etudiants/demande" className="btn btn-primary btn-sm mt-4">
                Demander une chambre
              </Link>
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm">{derniere.id}</span>
                  <StatutBadge statut={derniere.statut} />
                </div>
                <p className="mt-2 text-sm">Chambre {derniere.typeSouhaite}</p>
                {derniere.chambreId && (
                  <p className="mt-3 rounded-lg bg-success/10 p-3 text-sm">
                    Chambre attribuée : <strong>{derniere.chambreId}</strong>
                    <br />
                    {derniere.clesRemises ? "Clés remises." : "Présentez-vous chez le concierge pour l'état des lieux et la remise des clés."}
                  </p>
                )}
                {derniere.motif && (derniere.statut === "rejetee" || derniere.statut === "liste_attente") && (
                  <p className="mt-3 rounded-lg bg-base-200 p-3 text-sm">Motif : {derniere.motif}</p>
                )}
              </div>
              <ul className="space-y-2 border-base-300 text-sm sm:border-l sm:pl-4">
                {derniere.historique.map((h, i) => (
                  <li key={i}>
                    <p>{h.action}</p>
                    <p className="text-xs text-base-content/60">{formatDate(h.date)}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      </div>

      <Card title="Mes échéances et reçus" className="mt-6">
        {paiements.length === 0 ? (
          <p className="text-sm text-base-content/60">Aucune échéance pour le moment. Elles apparaissent après l&apos;attribution d&apos;une chambre.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="table table-sm">
              <thead>
                <tr>
                  <th>Nature</th>
                  <th>Semestre</th>
                  <th>Montant</th>
                  <th>Statut</th>
                  <th>Reçu</th>
                </tr>
              </thead>
              <tbody>
                {paiements.map((p) => (
                  <tr key={p.id}>
                    <td className="capitalize">{p.nature}</td>
                    <td>{p.semestre}</td>
                    <td className="tabular-nums">{formatFCFA(p.montant)}</td>
                    <td>{p.statut === "valide" ? <span className="badge badge-sm badge-success">Payé</span> : <span className="badge badge-sm badge-warning">À payer à la banque</span>}</td>
                    <td className="font-mono text-xs">{p.recu ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
