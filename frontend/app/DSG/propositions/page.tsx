"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card, { Champ } from "@/Component/Card";
import Icon from "@/Component/Icon";
import {
  formatDate,
  formatFCFA,
  LIBELLES_CONSTAT,
  LIBELLES_DEGAT,
  LIBELLES_GRAVITE,
  montantConstat,
  nomComplet,
  Passeport,
  retenueProposee,
  ZONES,
} from "@/lib/data";
import { useResiGest } from "@/lib/store";

/** Points que le gestionnaire doit contrôler avant de décider. */
function elementsAVerifier(p: Passeport): string[] {
  const points: string[] = [];
  const brut = p.constats.reduce((s, c) => s + montantConstat(c), 0);
  p.constats
    .filter((c) => c.corrigeParConcierge)
    .forEach((c) => points.push(`${c.id} (${ZONES[c.zone] ?? c.zone}) : ${c.statut === "REJETE" ? "écarté" : "corrigé"} par le concierge.`));
  p.constats
    .filter((c) => c.statut === "NOUVELLE" && c.confiance < 0.85)
    .forEach((c) => points.push(`${c.id} retenu avec une confiance de ${Math.round(c.confiance * 100)} % : comparez les photos.`));
  const pre = p.constats.filter((c) => c.statut === "PREEXISTANT").length;
  if (pre) points.push(`${pre} défaut(s) déjà présent(s) à l'entrée, non facturé(s).`);
  if (brut > p.caution) points.push(`Le total des constats (${formatFCFA(brut)}) dépasse la caution : la retenue est plafonnée.`);
  points.push("Barème FICTIF de démonstration, à remplacer par le barème officiel de la DSG.");
  return points;
}

export default function PropositionsPage() {
  const { etat } = useResiGest();
  const liste = [...etat.passeports]
    .filter((p) => p.statut !== "ANALYSE")
    .sort((a, b) => (a.statut === b.statut ? b.dateAnalyse.localeCompare(a.dateAnalyse) : a.statut === "PROPOSITION" ? -1 : 1));
  const [selection, setSelection] = useState<string | null>(null);
  const p = liste.find((x) => x.id === selection) ?? liste[0];
  const nom = (id: string) => nomComplet(etat.etudiants.find((e) => e.id === id));

  return (
    <>
      <EnTetePage
        titre="Propositions de retenue"
        description="Retenues sur caution proposées à partir du passeport de chambre (US13). Aucune retenue n'est appliquée sans votre décision."
      />
      <div className="grid items-start gap-6 lg:grid-cols-[300px_1fr]">
        <Card flush title="Propositions" actions={<span className="badge badge-sm badge-soft badge-warning">{liste.filter((x) => x.statut === "PROPOSITION").length} à décider</span>}>
          {liste.length === 0 ? (
            <p className="p-5 text-sm text-base-content/60">Aucune proposition reçue du concierge.</p>
          ) : (
            <ul className="divide-y divide-base-300">
              {liste.map((x) => (
                <li key={x.id}>
                  <button
                    onClick={() => setSelection(x.id)}
                    aria-pressed={x.id === p?.id}
                    className={`w-full border-l-4 px-4 py-3 text-left ${x.id === p?.id ? "border-primary bg-primary/5" : "border-transparent hover:bg-base-200"}`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-sm font-semibold">{x.chambreId}</span>
                      <span className={`badge badge-xs badge-soft ${x.statut === "PROPOSITION" ? "badge-warning" : "badge-success"}`}>
                        {x.statut === "PROPOSITION" ? "À décider" : "Décidée"}
                      </span>
                    </div>
                    <p className="mt-0.5 text-xs text-base-content/60">
                      {nom(x.etudiantId)} · {formatDate(x.dateAnalyse)}
                    </p>
                    <p className="text-xs font-medium">Retenue proposée : {formatFCFA(retenueProposee(x))}</p>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {p && <DetailProposition key={p.id} p={p} etudiant={nom(p.etudiantId)} />}
      </div>
    </>
  );
}

function DetailProposition({ p, etudiant }: { p: Passeport; etudiant: string }) {
  const { dispatch, session } = useResiGest();
  const proposee = retenueProposee(p);
  const [mode, setMode] = useState<"proposee" | "autre">("proposee");
  const [montant, setMontant] = useState(String(proposee));
  const [motif, setMotif] = useState("");
  const [erreur, setErreur] = useState("");
  const decide = p.statut === "VALIDEE";

  async function decider() {
    const retenue = mode === "proposee" ? proposee : Number(montant.replace(/\s/g, ""));
    if (!Number.isFinite(retenue) || retenue < 0) return setErreur("Saisissez un montant valide.");
    if (retenue > p.caution) return setErreur("La retenue ne peut pas dépasser la caution versée.");
    if (!motif.trim()) return setErreur("Indiquez le motif de votre décision.");
    setErreur("");
    await dispatch({ type: "deciderRetenue", passeportId: p.id, retenue, motif: motif.trim(), auteur: session?.nom ?? "Gestionnaire DSG" });
  }

  return (
    <div className="space-y-6">
      <Card title={`Passeport ${p.id}`} subtitle={`Chambre ${p.chambreId} · ${etudiant}`}>
        <dl className="grid gap-4 sm:grid-cols-4">
          <Champ label="Caution versée">{formatFCFA(p.caution)}</Champ>
          <Champ label="Total proposé">
            <span className="text-error">{formatFCFA(proposee)}</span>
          </Champ>
          <Champ label="Restitution estimée">
            <span className="text-success">{formatFCFA(p.caution - proposee)}</span>
          </Champ>
          <Champ label="Analyse du">{formatDate(p.dateAnalyse)}</Champ>
        </dl>
      </Card>

      <Card flush title="Montants par constat">
        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead className="bg-base-200/60">
              <tr>
                <th>Constat</th>
                <th>Zone</th>
                <th>Dégradation</th>
                <th>Confiance</th>
                <th>Statut</th>
                <th className="text-right">Montant</th>
              </tr>
            </thead>
            <tbody>
              {p.constats.map((c) => {
                const [lib, ton] = LIBELLES_CONSTAT[c.statut];
                return (
                  <tr key={c.id} className={montantConstat(c) ? "" : "text-base-content/50"}>
                    <td className="font-mono text-xs">{c.id}</td>
                    <td>{ZONES[c.zone] ?? c.zone}</td>
                    <td>
                      {LIBELLES_DEGAT[c.type]} · {LIBELLES_GRAVITE[c.gravite].toLowerCase()}
                    </td>
                    <td className="tabular-nums">{Math.round(c.confiance * 100)} %</td>
                    <td>
                      <span className={`badge badge-xs badge-soft ${ton}`}>{lib}</span>
                    </td>
                    <td className="text-right font-medium tabular-nums">{montantConstat(c) ? formatFCFA(montantConstat(c)) : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
            <tfoot>
              <tr className="text-base-content">
                <td colSpan={5} className="text-right">
                  Retenue proposée (plafonnée à la caution)
                </td>
                <td className="text-right text-base font-bold tabular-nums">{formatFCFA(proposee)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </Card>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card title="Éléments à vérifier">
          <ul className="space-y-2 text-sm">
            {elementsAVerifier(p).map((e) => (
              <li key={e} className="flex gap-2">
                <Icon name="alert" className="mt-0.5 size-4 shrink-0 text-warning" />
                {e}
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Décision">
          {decide && p.decision ? (
            <div className="text-sm">
              <p>
                Retenue validée : <strong>{formatFCFA(p.decision.retenue)}</strong> · restitution {formatFCFA(p.caution - p.decision.retenue)}
              </p>
              <p className="mt-1 text-base-content/70">Motif : {p.decision.motif}</p>
              <p className="mt-1 text-xs text-base-content/60">
                {p.decision.auteur} · {formatDate(p.decision.date)}
              </p>
            </div>
          ) : (
            <div className="space-y-3 text-sm">
              <label className="flex cursor-pointer items-center gap-2">
                <input type="radio" className="radio radio-sm radio-primary" checked={mode === "proposee"} onChange={() => setMode("proposee")} />
                Valider la retenue proposée ({formatFCFA(proposee)})
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="radio" className="radio radio-sm radio-primary" checked={mode === "autre"} onChange={() => setMode("autre")} />
                Retenir un autre montant
              </label>
              {mode === "autre" && (
                <input inputMode="numeric" className="input input-sm w-48" value={montant} onChange={(e) => setMontant(e.target.value)} aria-label="Montant retenu (FCFA)" />
              )}
              <label className="block">
                <span className="mb-1 block text-xs font-semibold">Motif</span>
                <textarea className="textarea w-full" rows={2} value={motif} onChange={(e) => setMotif(e.target.value)} placeholder="Ex. constats confirmés sur photos" />
              </label>
              {erreur && <p className="text-error">{erreur}</p>}
              <button className="btn btn-primary btn-sm" onClick={decider}>
                Enregistrer la décision
              </button>
            </div>
          )}
        </Card>
      </div>

      <Card title="Trace">
        <ul className="space-y-3 text-sm">
          {p.trace.map((t, i) => (
            <li key={i} className="flex gap-3">
              <span className="mt-1.5 size-2 shrink-0 rounded-full bg-primary" />
              <div>
                <p>{t.action}</p>
                <p className="text-xs text-base-content/60">
                  {formatDate(t.date)} · {t.auteur}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
