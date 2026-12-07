"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import { formatFCFA, TARIFS, TypeChambre } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

export default function DemandeChambre() {
  const { etat, dispatch, session } = useResiGest();
  const router = useRouter();
  const etu = useEtudiant(session?.etudiantId);
  const [type, setType] = useState<TypeChambre>("double");
  const [reprise, setReprise] = useState(false);
  const [chambreReprise, setChambreReprise] = useState("");
  const [commentaire, setCommentaire] = useState("");
  if (!etu) return null;

  const enCours = etat.demandes.find((d) => d.etudiantId === etu.id && d.statut !== "rejetee");

  if (enCours) {
    return (
      <>
        <EnTetePage titre="Demande de chambre" />
        <Card className="max-w-xl">
          <p className="text-sm">
            Vous avez déjà une demande en cours (<span className="font-mono">{enCours.id}</span>).
          </p>
          <Link href="/Etudiants" className="btn btn-sm btn-outline mt-4">
            Suivre ma demande
          </Link>
        </Card>
      </>
    );
  }

  if (etu.quitus !== "valide") {
    return (
      <>
        <EnTetePage titre="Demande de chambre" />
        <Card className="max-w-xl">
          <p className="text-sm">Votre quitus doit être validé par la comptabilité avant de pouvoir déposer une demande.</p>
          <Link href="/Etudiants/verification" className="btn btn-sm btn-primary mt-4">
            Voir mon quitus
          </Link>
        </Card>
      </>
    );
  }

  return (
    <>
      <EnTetePage titre="Demande de chambre" description="Votre demande sera instruite par la DSG. Le bâtiment est attribué selon votre sexe." />
      <Card className="max-w-2xl">
        <form
          className="space-y-5"
          onSubmit={(e) => {
            e.preventDefault();
            dispatch({
              type: "deposer",
              etudiantId: etu.id,
              typeSouhaite: type,
              reprise,
              chambreReprise: reprise ? chambreReprise.trim().toUpperCase() || undefined : undefined,
              commentaire: commentaire.trim() || undefined,
              auteur: `${etu.prenom} ${etu.nom}`,
            });
            router.push("/Etudiants");
          }}
        >
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Type de chambre</legend>
            <div className="grid gap-3 sm:grid-cols-2">
              {(["simple", "double"] as TypeChambre[]).map((t) => (
                <label key={t} className={`cursor-pointer rounded-box border p-4 ${type === t ? "border-primary bg-primary/5" : "border-base-300"}`}>
                  <input type="radio" name="type" className="radio radio-sm radio-primary mr-2" checked={type === t} onChange={() => setType(t)} />
                  <span className="font-medium capitalize">Chambre {t}</span>
                  <span className="mt-1 block text-xs text-base-content/60">{formatFCFA(TARIFS.loyer[t])} / semestre</span>
                </label>
              ))}
            </div>
          </fieldset>

          <label className="flex cursor-pointer items-start gap-3">
            <input type="checkbox" className="checkbox checkbox-sm checkbox-primary mt-0.5" checked={reprise} onChange={(e) => setReprise(e.target.checked)} />
            <span className="text-sm">
              <span className="font-medium">Je reprends ma chambre actuelle</span>
              <span className="block text-base-content/60">Pas de caution à verser en cas de reprise.</span>
            </span>
          </label>
          {reprise && (
            <input className="input w-full sm:w-60" placeholder="N° de chambre (ex. B3-105)" value={chambreReprise} onChange={(e) => setChambreReprise(e.target.value)} />
          )}

          <label className="block">
            <span className="mb-1 block text-sm font-medium">Commentaire (facultatif)</span>
            <textarea className="textarea w-full" rows={3} value={commentaire} onChange={(e) => setCommentaire(e.target.value)} />
          </label>

          <div className="rounded-box bg-base-200 p-4 text-sm">
            Pièces jointes automatiquement : autorisation d&apos;accès {etu.autorisationAcces ? "✓" : "✗"}, quitus validé ✓.
            {!reprise && ` Caution exigée à l'attribution : ${formatFCFA(TARIFS.caution)}.`}
          </div>

          <button className="btn btn-primary">Déposer ma demande</button>
        </form>
      </Card>
    </>
  );
}
