"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { appelApi, imageAutorisee } from "@/lib/api";
import { EnTetePage } from "@/Component/AppShell";
import Card from "@/Component/Card";
import Icon from "@/Component/Icon";
import Modal from "@/Component/Modal";
import { EtatDesLieux, formatDate } from "@/lib/data";
import { useResiGest } from "@/lib/store";

type Cible = { mode: "entree"; demandeId: string; chambreId: string; etudiantId: string };
type PhotoEntree = { nom: string; url: string };

export default function ConciergePage() {
  const { etat, dispatch, session } = useResiGest();
  const [cible, setCible] = useState<Cible | null>(null);
  const nom = (id: string) => {
    const e = etat.etudiants.find((x) => x.id === id);
    return e ? `${e.prenom} ${e.nom}` : id;
  };

  const aRemettre = etat.demandes.filter((d) => d.statut === "attribuee" && !d.clesRemises);
  // Dossiers des étudiants déjà en chambre : ils restent chez la conciergerie
  // jusqu'à la sortie (passeport de chambre avec le modèle d'analyse des dégâts).
  const residents = etat.demandes.filter((d) => d.statut === "attribuee" && d.clesRemises);

  return (
    <>
      <EnTetePage titre="Remise des clés" description="Réceptionnez le dossier de l'étudiant, photographiez la chambre puis remettez les clés." />

      <Card title="Remises de clés en attente" actions={<span className="badge badge-sm badge-soft badge-warning">{aRemettre.length}</span>}>
        {aRemettre.length === 0 ? (
          <p className="text-sm text-base-content/60">Aucune remise de clés en attente.</p>
        ) : (
          <ul className="divide-y divide-base-300">
            {aRemettre.map((d) => (
              <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <p className="font-medium">
                    {nom(d.etudiantId)} → <span className="text-primary">{d.chambreId}</span>
                  </p>
                  <p className="text-xs text-base-content/60">
                    {d.id} · attribuée le {formatDate(d.historique[d.historique.length - 1].date)}
                  </p>
                  <p className="mt-1">
                    {d.dossierValide ? (
                      <span className="badge badge-sm badge-soft badge-success">Dossier validé</span>
                    ) : (
                      <span className="badge badge-sm badge-soft badge-warning">Dossier à réceptionner</span>
                    )}
                  </p>
                </div>
                <div className="flex w-full flex-col gap-3 sm:w-auto sm:items-end">
                  {!d.dossierValide ? (
                    <button
                      className="btn btn-primary btn-sm"
                      onClick={() => dispatch({ type: "validerDossierConcierge", attributionUuid: d.attributionUuid! })}
                    >
                      Réceptionner le dossier
                    </button>
                  ) : (
                    <>
                      <PhotosEntree attributionUuid={d.attributionUuid!} />
                      <button className="btn btn-primary btn-sm" onClick={() => setCible({ mode: "entree", demandeId: d.id, chambreId: d.chambreId!, etudiantId: d.etudiantId })}>
                        État des lieux d&apos;entrée & clés
                      </button>
                    </>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card
        className="mt-6"
        title="Étudiants en chambre"
        subtitle="Dossiers conservés à la conciergerie jusqu'à la sortie : dégradations vérifiées au passeport de sortie."
        actions={<span className="badge badge-sm badge-soft badge-info">{residents.length}</span>}
      >
        {residents.length === 0 ? (
          <p className="text-sm text-base-content/60">Aucun étudiant en chambre pour le moment.</p>
        ) : (
          <ul className="divide-y divide-base-300">
            {residents.map((d) => (
              <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <p className="font-medium">
                    {nom(d.etudiantId)} → <span className="text-primary">{d.chambreId}</span>
                  </p>
                  <p className="text-xs text-base-content/60">
                    {d.id} · clés remises le {formatDate(d.historique[d.historique.length - 1].date)}
                  </p>
                </div>
                <Link href="/Concierge/passeport" className="btn btn-outline btn-sm border-base-300">
                  <Icon name="qr" className="size-4" /> Passeport de sortie
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <p className="mt-4 text-sm text-base-content/60">
        Pour une sortie, utilisez le{" "}
        <Link href="/Concierge/passeport" className="link link-primary">
          passeport de sortie
        </Link>{" "}
        : les photos d&apos;entrée et de sortie y sont comparées zone par zone.
      </p>

      {cible && (
        <FormulaireEDL
          titre={`Entrée · ${cible.chambreId} · ${nom(cible.etudiantId)}`}
          onClose={() => setCible(null)}
          onValider={async (etatChambre, observations) => {
            const ok = await dispatch({
              type: "remettreCles",
              demandeId: cible.demandeId,
              edl: { chambreId: cible.chambreId, etudiantId: cible.etudiantId, etat: etatChambre, observations },
              auteur: session?.nom ?? "Concierge",
            });
            if (ok) setCible(null);
          }}
        />
      )}
    </>
  );
}

/** Photos d'entrée de la chambre (facultatives), jointes avant la remise des clés. */
function PhotosEntree({ attributionUuid }: { attributionUuid: string }) {
  const [photos, setPhotos] = useState<{ nom: string; url: string; apercu: string }[]>([]);
  const [fichiers, setFichiers] = useState<File[]>([]);
  const [rafraichir, setRafraichir] = useState(0);
  const { dispatch } = useResiGest();

  useEffect(() => {
    let annule = false;
    const apercus: string[] = [];
    (async () => {
      try {
        const liste = await appelApi<PhotoEntree[]>(`/attributions/${attributionUuid}/photos-entree`);
        const avecApercus: { nom: string; url: string; apercu: string }[] = [];
        for (const photo of liste) {
          try {
            const apercu = await imageAutorisee(photo.url);
            if (annule) {
              URL.revokeObjectURL(apercu);
              return;
            }
            apercus.push(apercu);
            avecApercus.push({ nom: photo.nom, url: photo.url, apercu });
          } catch {
            /* image indisponible : ignorée */
          }
        }
        if (!annule) setPhotos(avecApercus);
      } catch {
        /* photos indisponibles : zone vide */
      }
    })();
    return () => {
      annule = true;
      for (const u of apercus) URL.revokeObjectURL(u);
    };
  }, [attributionUuid, rafraichir]);

  return (
    <div className="w-full max-w-sm rounded-box border border-base-300 p-3">
      <p className="mb-2 text-sm font-medium">Photos d&apos;entrée (facultatif)</p>
      {photos.length > 0 && (
        <div className="mb-2 flex flex-wrap gap-2">
          {photos.map((p) => (
            // eslint-disable-next-line @next/next/no-img-element -- aperçu d'une image protégée (URL d'objet)
            <img key={p.url} src={p.apercu} className="h-20 w-20 rounded-box border border-base-300 object-cover" alt={p.nom} />
          ))}
        </div>
      )}
      <div className="flex items-center gap-2">
        <input
          type="file"
          accept="image/*"
          capture="environment"
          multiple
          className="file-input file-input-sm"
          onChange={(e) => setFichiers(Array.from(e.target.files ?? []))}
        />
        <button
          className="btn btn-sm btn-outline"
          disabled={fichiers.length === 0}
          onClick={async () => {
            await dispatch({ type: "ajouterPhotosEntree", attributionUuid, photos: fichiers });
            setFichiers([]);
            setRafraichir((n) => n + 1);
          }}
        >
          Ajouter les photos d&apos;entrée
        </button>
      </div>
    </div>
  );
}

function FormulaireEDL({
  titre,
  onClose,
  onValider,
}: {
  titre: string;
  onClose: () => void;
  onValider: (etat: EtatDesLieux["etat"], observations: string) => Promise<void>;
}) {
  const [etat, setEtat] = useState<EtatDesLieux["etat"]>("bon");
  const [observations, setObservations] = useState("");
  return (
    <Modal
      open
      onClose={onClose}
      title={titre}
      footer={
        <>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            Annuler
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => onValider(etat, observations.trim())}>
            Valider et remettre les clés
          </button>
        </>
      }
    >
      <p className="mb-2 text-sm font-medium">État général de la chambre</p>
      <div className="join">
        {(["bon", "moyen", "degrade"] as const).map((v) => (
          <button key={v} type="button" className={`btn btn-sm join-item ${etat === v ? "btn-primary" : "btn-outline border-base-300"}`} onClick={() => setEtat(v)}>
            {v === "degrade" ? "Dégradé" : v[0].toUpperCase() + v.slice(1)}
          </button>
        ))}
      </div>
      <label className="mt-4 block">
        <span className="mb-1 block text-sm font-medium">Observations (mobilier, murs, sanitaires, clés…)</span>
        <textarea className="textarea w-full" rows={3} value={observations} onChange={(e) => setObservations(e.target.value)} />
      </label>
    </Modal>
  );
}
