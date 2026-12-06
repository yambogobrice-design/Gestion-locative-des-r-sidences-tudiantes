"use client";

import Link from "next/link";
import { EnTetePage } from "@/Component/AppShell";
import { StatutBadge } from "@/Component/Badge";
import Card, { StatCard } from "@/Component/Card";
import { BATIMENTS, formatDate, placesLibres } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function TableauDeBordDSG() {
  const { etat } = useResiGest();
  const { chambres, demandes, etudiants } = etat;

  const capacite = chambres.filter((c) => c.etat !== "maintenance").reduce((s, c) => s + c.capacite, 0);
  const occupes = chambres.reduce((s, c) => s + c.occupants.length, 0);
  const libres = chambres.reduce((s, c) => s + placesLibres(c), 0);
  const aInstruire = demandes.filter((d) => d.statut === "soumise" || d.statut === "en_instruction");
  const attente = demandes.filter((d) => d.statut === "liste_attente").length;
  const aAttribuer = demandes.filter((d) => d.statut === "validee").length;
  const nom = (id: string) => {
    const e = etudiants.find((x) => x.id === id);
    return e ? `${e.prenom} ${e.nom}` : id;
  };

  return (
    <>
      <EnTetePage
        titre="Tableau de bord"
        description="Occupation des résidences et demandes en cours, campus de Ouagadougou."
        actions={
          <div className="flex gap-2">
            <Link href="/DSG/demandes" className="btn btn-primary btn-sm">
              Instruire les demandes
            </Link>
            <Link href="/DSG/attribution" className="btn btn-outline btn-sm">
              Attribuer une chambre
            </Link>
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Taux d'occupation" value={`${Math.round((occupes / capacite) * 100)} %`} hint={`${occupes} places occupées sur ${capacite}`} icon="building" />
        <StatCard label="Places disponibles" value={libres} hint="Hors chambres en maintenance" icon="bed" tone="secondary" />
        <StatCard label="Demandes à instruire" value={aInstruire.length} hint={`${aAttribuer} validée(s) en attente d'attribution`} icon="inbox" tone="warning" />
        <StatCard label="Liste d'attente" value={attente} hint="Étudiants sans place disponible" icon="clock" tone="info" />
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.2fr_1fr]">
        <Card title="Occupation par bâtiment">
          <ul className="space-y-4">
            {BATIMENTS.map((b) => {
              const cs = chambres.filter((c) => c.batiment === b.code);
              const cap = cs.filter((c) => c.etat !== "maintenance").reduce((s, c) => s + c.capacite, 0);
              const occ = cs.reduce((s, c) => s + c.occupants.length, 0);
              const pct = cap ? Math.round((occ / cap) * 100) : 0;
              return (
                <li key={b.code}>
                  <div className="mb-1 flex items-center justify-between text-sm">
                    <span className="font-medium">
                      Bâtiment {b.code}{" "}
                      <span className={`badge badge-xs ml-1 ${b.genre === "M" ? "badge-info" : "badge-accent"}`}>{b.genre === "M" ? "Garçons" : "Filles"}</span>
                    </span>
                    <span className="tabular-nums text-base-content/60">
                      {occ}/{cap} places · {cap - occ} libre(s)
                    </span>
                  </div>
                  <progress className={`progress w-full ${pct >= 90 ? "progress-error" : pct >= 70 ? "progress-warning" : "progress-secondary"}`} value={pct} max={100} />
                </li>
              );
            })}
          </ul>
        </Card>

        <Card
          title="Demandes à instruire"
          actions={
            <Link href="/DSG/demandes" className="link link-primary text-sm">
              Tout voir
            </Link>
          }
        >
          {aInstruire.length === 0 ? (
            <p className="text-sm text-base-content/60">Aucune demande en attente d&apos;instruction.</p>
          ) : (
            <ul className="divide-y divide-base-300">
              {aInstruire.map((d) => (
                <li key={d.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{nom(d.etudiantId)}</p>
                    <p className="text-xs text-base-content/60">
                      {d.id} · chambre {d.typeSouhaite} · déposée le {formatDate(d.dateDepot)}
                    </p>
                  </div>
                  <StatutBadge statut={d.statut} />
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </>
  );
}
