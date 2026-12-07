"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import { QuitusBadge } from "@/Component/Badge";
import Card from "@/Component/Card";
import { SEMESTRE_COURANT } from "@/lib/data";
import { useEtudiant, useResiGest } from "@/lib/store";

export default function VerificationQuitus() {
  const { dispatch, session } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  const [reference, setReference] = useState("");
  const [erreur, setErreur] = useState("");
  if (!etu) return null;

  const modifiable = etu.quitus === "non_soumis" || etu.quitus === "rejete";

  return (
    <>
      <EnTetePage titre="Quitus semestriel" description={`Faites valider votre versement du semestre ${SEMESTRE_COURANT} par la comptabilité.`} />
      <Card className="max-w-xl">
        <div className="mb-4 flex items-center gap-2 text-sm">
          Statut actuel : <QuitusBadge statut={etu.quitus} />
        </div>
        {modifiable ? (
          <form
            className="space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              if (reference.trim().length < 4) return setErreur("Saisissez la référence du bordereau bancaire.");
              dispatch({ type: "soumettreQuitus", etudiantId: etu.id, reference: reference.trim() });
            }}
          >
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Référence du bordereau de versement</span>
              <input className="input w-full" value={reference} onChange={(e) => {
                  setReference(e.target.value);
                  setErreur("");
                }} placeholder="Ex. BOA-123456" />
              {erreur && <span className="mt-1 block text-xs text-error">{erreur}</span>}
            </label>
            <button className="btn btn-primary">Soumettre mon quitus</button>
          </form>
        ) : (
          <p className="text-sm text-base-content/70">
            Référence transmise : <span className="font-mono">{etu.quitusReference ?? "—"}</span>.{" "}
            {etu.quitus === "soumis" ? "La comptabilité vérifie votre versement." : "Votre quitus est validé."}
          </p>
        )}
      </Card>
    </>
  );
}
