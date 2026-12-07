"use client";

import { useState } from "react";
import { EnTetePage } from "@/Component/AppShell";
import Card, { StatCard } from "@/Component/Card";
import Icon from "@/Component/Icon";
import { aujourdhui, BATIMENTS, CAMPUS, formatDate, formatFCFA, nomComplet, placesLibres, resteAPayer } from "@/lib/data";
import { useResiGest } from "@/lib/store";

const PAR_PAGE = 4;

function telechargerCSV(nom: string, lignes: (string | number)[][]) {
  const csv = lignes.map((l) => l.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(";")).join("\r\n");
  // BOM pour qu'Excel lise correctement les accents
  const url = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = nom;
  a.click();
  URL.revokeObjectURL(url);
}

/** Tableau de bord DSG (maquette 5, US05). */
export default function TableauDeBordDSG() {
  const { etat, dispatch } = useResiGest();
  const { chambres, demandes, etudiants, paiements } = etat;
  const [page, setPage] = useState(0);
  const jour = aujourdhui();

  const capacite = chambres.filter((c) => c.etat !== "maintenance").reduce((s, c) => s + c.capacite, 0);
  const occupes = chambres.reduce((s, c) => s + c.occupants.length, 0);
  const chambresLibres = chambres.filter((c) => placesLibres(c) > 0).length;
  const enMaintenance = chambres.filter((c) => c.etat === "maintenance").length;
  const enAttente = demandes.filter((d) => d.statut === "soumise" || d.statut === "en_instruction").length;
  const nonLues = etat.notifications.filter((n) => !n.lu).length;

  const impayes = paiements
    .filter((p) => p.nature === "loyer" && p.statut === "en_attente" && p.echeance)
    .map((p) => ({
      p,
      e: etudiants.find((x) => x.id === p.etudiantId),
      chambre: chambres.find((c) => c.occupants.includes(p.etudiantId))?.id ?? "—",
      enRetard: p.echeance! < jour,
    }))
    // Les plus récents d'abord
    .sort((a, b) => b.p.echeance!.localeCompare(a.p.echeance!));
  const enRetard = impayes.filter((i) => i.enRetard);
  const montantRetard = enRetard.reduce((s, i) => s + resteAPayer(i.p), 0);
  const pages = Math.max(1, Math.ceil(impayes.length / PAR_PAGE));
  const pageCourante = Math.min(page, pages - 1);
  const visibles = impayes.slice(pageCourante * PAR_PAGE, (pageCourante + 1) * PAR_PAGE);

  const parBatiment = BATIMENTS.map((b) => {
    const cs = chambres.filter((c) => c.batiment === b.code);
    const cap = cs.filter((c) => c.etat !== "maintenance").reduce((s, c) => s + c.capacite, 0);
    const occ = cs.reduce((s, c) => s + c.occupants.length, 0);
    return { ...b, cap, occ, pct: cap ? Math.round((occ / cap) * 100) : 0 };
  });

  const exporterExcel = () =>
    telechargerCSV(`resigest-impayes-${jour}.csv`, [
      ["Étudiant", "Matricule", "Chambre", "Échéance", "Montant dû (FCFA)", "Statut"],
      ...impayes.map((i) => [nomComplet(i.e), i.e?.matricule ?? "", i.chambre, formatDate(i.p.echeance!), resteAPayer(i.p), i.enRetard ? "Impayé" : "En attente"]),
    ]);

  return (
    <div className="zone-impression">
      <EnTetePage
        titre="Tableau de bord"
        description={
          <label className="flex items-center gap-2">
            Campus :
            <select className="select select-sm w-56 text-base-content" defaultValue={CAMPUS}>
              <option value={CAMPUS}>{CAMPUS} (campus pilote)</option>
            </select>
          </label>
        }
        actions={
          <div className="flex gap-2 print:hidden">
            <button className="btn btn-sm btn-outline border-base-300" onClick={exporterExcel}>
              <Icon name="sheet" className="size-4 text-primary" /> Exporter Excel
            </button>
            <button className="btn btn-sm btn-primary" onClick={() => window.print()}>
              <Icon name="printer" className="size-4" /> Exporter PDF
            </button>
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Taux d'occupation" value={`${Math.round((occupes / capacite) * 100)} %`} hint={`${occupes} / ${capacite} places occupées`} icon="building" />
        <StatCard label="Chambres libres" value={chambresLibres} hint={`Disponibles immédiatement · ${enMaintenance} en maintenance`} icon="bed" tone="success" />
        <StatCard label="Demandes en attente" value={enAttente} hint="À instruire" icon="clock" tone="warning" />
        <StatCard label="Impayés" value={enRetard.length} hint={`${formatFCFA(montantRetard)} en retard`} icon="alert" tone="error" />
      </div>

      <Card
        className="mt-6"
        title="Notifications récentes"
        actions={
          nonLues > 0 ? (
            <button className="btn btn-ghost btn-xs" onClick={() => dispatch({ type: "marquerNotifsLues" })}>
              Tout marquer comme lu
            </button>
          ) : undefined
        }
      >
        {etat.notifications.length === 0 ? (
          <p className="text-sm text-base-content/60">Aucune notification.</p>
        ) : (
          <ul className="max-h-72 space-y-2 overflow-y-auto">
            {etat.notifications.slice(0, 10).map((n) => (
              <li key={n.id} className={`flex gap-2 rounded-lg p-2 text-sm ${n.lu ? "" : "bg-primary/5"}`}>
                <span className={`mt-1.5 size-2 shrink-0 rounded-full ${n.lu ? "bg-base-300" : "bg-primary"}`} />
                <div className="min-w-0 flex-1">
                  <p>{n.message}</p>
                  <p className="text-xs text-base-content/60">{formatDate(n.cree_le)}</p>
                </div>
                <span className="badge badge-xs badge-soft badge-neutral h-fit">{n.type}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card
        className="mt-6"
        title={`Occupation par bâtiment (${BATIMENTS[0].code} à ${BATIMENTS[BATIMENTS.length - 1].code})`}
        subtitle={`Taux de remplissage actuel sur le campus de ${CAMPUS}`}
        actions={
          <span className="flex items-center gap-2 text-xs text-base-content/60">
            <span className="size-2.5 rounded-full bg-primary" /> Taux d&apos;occupation (%)
          </span>
        }
      >
        <div className="grid h-56 grid-cols-6 items-end gap-4 sm:gap-10" role="list">
          {parBatiment.map((b) => (
            <div key={b.code} role="listitem" className="flex h-full flex-col items-center justify-end gap-2" title={`${b.occ} / ${b.cap} places`}>
              <span className="text-xs font-semibold tabular-nums">{b.pct} %</span>
              <div className="relative w-full max-w-14 flex-1 overflow-hidden rounded-t-md bg-primary/10">
                <div className="absolute inset-x-0 bottom-0 rounded-t-md bg-primary" style={{ height: `${b.pct}%` }} />
              </div>
              <span className="text-xs text-base-content/70">{b.code}</span>
            </div>
          ))}
        </div>
      </Card>

      <Card
        className="mt-6"
        flush
        title="Derniers impayés"
        subtitle={`Loyers échus non régularisés au ${formatDate(jour)}`}
        actions={<span className="badge badge-sm badge-soft badge-error">{enRetard.length} dossiers</span>}
      >
        <div className="overflow-x-auto">
          <table className="table table-sm">
            <thead className="bg-base-200/60">
              <tr>
                <th>Étudiant</th>
                <th>Matricule</th>
                <th>Chambre</th>
                <th>Échéance</th>
                <th className="text-right">Montant dû</th>
                <th>Statut</th>
              </tr>
            </thead>
            <tbody>
              {visibles.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-base-content/60">
                    Aucun impayé.
                  </td>
                </tr>
              )}
              {visibles.map(({ p, e, chambre, enRetard: retard }) => (
                <tr key={p.id}>
                  <td className="font-medium">{nomComplet(e)}</td>
                  <td className="font-mono text-xs">{e?.matricule}</td>
                  <td className="font-mono text-xs">{chambre}</td>
                  <td className="text-base-content/70">{formatDate(p.echeance!)}</td>
                  <td className="text-right font-medium tabular-nums">{formatFCFA(resteAPayer(p))}</td>
                  <td>
                    <span className={`badge badge-sm badge-soft ${retard ? "badge-error" : "badge-warning"}`}>{retard ? "Impayé" : "En attente"}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-base-300 px-5 py-3 text-xs text-base-content/60 print:hidden">
          <span>
            Affichage {impayes.length ? pageCourante * PAR_PAGE + 1 : 0}–{Math.min((pageCourante + 1) * PAR_PAGE, impayes.length)} sur {impayes.length}
          </span>
          <div className="join">
            <button className="btn btn-xs join-item" disabled={pageCourante === 0} onClick={() => setPage(pageCourante - 1)}>
              Précédent
            </button>
            {Array.from({ length: pages }, (_, i) => i)
              .filter((i) => Math.abs(i - pageCourante) <= 2)
              .map((i) => (
                <button key={i} className={`btn btn-xs join-item ${i === pageCourante ? "btn-primary" : ""}`} onClick={() => setPage(i)}>
                  {i + 1}
                </button>
              ))}
            <button className="btn btn-xs join-item" disabled={pageCourante >= pages - 1} onClick={() => setPage(pageCourante + 1)}>
              Suivant
            </button>
          </div>
        </div>
      </Card>
    </div>
  );
}
