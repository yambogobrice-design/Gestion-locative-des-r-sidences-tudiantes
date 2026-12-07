"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import React, { useEffect, useState } from "react";
import Icon from "@/Component/Icon";
import Logo2iE, { Pastille2iE } from "@/Component/Logo2iE";
import { ErreurApi } from "@/lib/api";
import { ACCUEIL_ROLE, COMPTES_DEMO, MOT_DE_PASSE_DEMO } from "@/lib/data";
import { useResiGest } from "@/lib/store";

export default function ConnexionPage() {
  const router = useRouter();
  const { connecter, session, pret } = useResiGest();
  const [identifiant, setIdentifiant] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [voirMdp, setVoirMdp] = useState(false);
  const [resterConnecte, setResterConnecte] = useState(false);
  const [erreur, setErreur] = useState("");
  const [aideMdp, setAideMdp] = useState(false);
  const [envoi, setEnvoi] = useState(false);

  // Déjà connecté : ouverture directe de son espace
  useEffect(() => {
    if (pret && session) router.replace(ACCUEIL_ROLE[session.role]);
  }, [pret, session, router]);

  async function soumettre(e: React.FormEvent) {
    e.preventDefault();
    if (!identifiant.trim() || !motDePasse) return setErreur("Saisissez votre identifiant et votre mot de passe.");
    setEnvoi(true);
    setErreur("");
    try {
      const s = await connecter(identifiant.trim(), motDePasse);
      // L'état de la page est conservé entre deux visites (cacheComponents) : on vide le
      // mot de passe pour qu'il ne reste pas saisi après la déconnexion.
      setMotDePasse("");
      router.push(ACCUEIL_ROLE[s.role]);
    } catch (err) {
      setErreur(err instanceof ErreurApi && err.statut !== 401 ? err.message : "Identifiant ou mot de passe incorrect.");
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-base-200">
      <header className="flex items-center justify-between border-b border-base-300 bg-base-100 px-6 py-4 sm:px-10">
        <div className="flex items-center gap-3">
          <Pastille2iE />
          <div className="leading-tight">
            <p className="text-sm font-semibold">2iE · DSG</p>
            <p className="text-xs text-base-content/60">Ouagadougou, Burkina Faso</p>
          </div>
        </div>
        <span className="badge badge-soft badge-primary gap-1">
          <Icon name="shield" className="size-3.5" /> Portail officiel
        </span>
      </header>

      <main className="grid flex-1 lg:grid-cols-2">
        {/* Panneau de présentation : occupe la moitié gauche de l'écran */}
        <section className="relative hidden flex-col justify-end gap-6 overflow-hidden bg-primary px-12 py-16 text-primary-content lg:flex xl:px-20">
          <Image src="/image.png" alt="Résidence étudiante de 2iE à Ouagadougou" fill priority sizes="50vw" className="object-cover" />
          {/* Voile bleu pour la lisibilité du texte */}
          <div className="absolute inset-0 bg-linear-to-t from-primary via-primary/75 to-primary/20" />
          <div className="relative flex flex-col gap-6">
          <Logo2iE taille="lg" inverse avecNom />
          <div>
            <p className="text-4xl font-bold">ResiGest</p>
            <p className="mt-3 max-w-lg text-lg text-primary-content/85">
              Gestion locative des résidences étudiantes du campus de Ouagadougou : demandes, attributions, paiements et états des lieux.
            </p>
          </div>
          <ul className="grid max-w-lg grid-cols-2 gap-3 text-sm">
            {["Étudiants", "Gestionnaire DSG", "Concierge", "Comptable"].map((p) => (
              <li key={p} className="rounded-field bg-white/15 px-4 py-3 backdrop-blur-sm">
                {p}
              </li>
            ))}
          </ul>
          </div>
        </section>

        <div className="flex items-center justify-center bg-base-100 px-6 py-10 sm:px-12">
        <div className="w-full max-w-md">
          <div className="text-center">
            <div className="inline-block rounded-box border border-base-300 px-3 py-2">
              <Logo2iE taille="sm" />
            </div>
            <p className="mt-3 text-2xl font-bold text-primary">ResiGest</p>
            <p className="text-xs text-base-content/60">Direction des Services Généraux · 2iE</p>
            <p className="mt-2 text-sm text-base-content/70">
              Plateforme de gestion locative des
              <br />
              résidences étudiantes
            </p>
          </div>

          <form onSubmit={soumettre} className="mt-6 space-y-4" noValidate>
            <label className="block">
              <span className="mb-1 block text-xs font-semibold">Identifiant</span>
              <span className={`input w-full ${erreur && !identifiant.trim() ? "input-error" : ""}`}>
                <Icon name="user" className="size-4 opacity-50" />
                <input
                  autoComplete="username"
                  placeholder="Matricule 2iE ou identifiant agent"
                  value={identifiant}
                  onChange={(e) => {
                    setIdentifiant(e.target.value);
                    setErreur("");
                  }}
                />
              </span>
            </label>
            <label className="block">
              <span className="mb-1 block text-xs font-semibold">Mot de passe</span>
              <span className={`input w-full ${erreur && !motDePasse ? "input-error" : ""}`}>
                <Icon name="lock" className="size-4 opacity-50" />
                <input
                  type={voirMdp ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="••••••••••••"
                  value={motDePasse}
                  onChange={(e) => {
                    setMotDePasse(e.target.value);
                    setErreur("");
                  }}
                />
                <button
                  type="button"
                  className="text-base-content/50 hover:text-base-content"
                  onClick={() => setVoirMdp((v) => !v)}
                  aria-label={voirMdp ? "Masquer le mot de passe" : "Afficher le mot de passe"}
                >
                  <Icon name={voirMdp ? "eyeOff" : "eye"} className="size-4" />
                </button>
              </span>
            </label>

            <div className="flex items-center justify-between text-xs">
              <label className="flex cursor-pointer items-center gap-2 text-base-content/70">
                <input type="checkbox" className="checkbox checkbox-xs" checked={resterConnecte} onChange={(e) => setResterConnecte(e.target.checked)} />
                Rester connecté
              </label>
              <button type="button" className="font-semibold text-primary hover:underline" onClick={() => setAideMdp((v) => !v)}>
                Mot de passe oublié ?
              </button>
            </div>
            {aideMdp && (
              <p className="rounded-field bg-base-200 p-3 text-xs text-base-content/70">
                Adressez-vous à la Direction des Services Généraux pour réinitialiser votre mot de passe.
              </p>
            )}

            {erreur && (
              <p role="alert" className="text-sm text-error">
                {erreur}
              </p>
            )}

            <button type="submit" className="btn btn-primary w-full" disabled={envoi}>
              {envoi ? <span className="loading loading-spinner loading-sm" /> : "Se connecter"}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-base-content/50">
            Accès unifié : Étudiants · Gestionnaire DSG · Concierge · Comptable
          </p>

          <details className="mt-4 rounded-field bg-base-200 px-3 py-2 text-xs text-base-content/70">
            <summary className="cursor-pointer font-medium">Comptes de démonstration</summary>
            <p className="mt-2">
              Jeu de données fictif, mot de passe commun <span className="font-mono">{MOT_DE_PASSE_DEMO}</span>. Identifiants :
            </p>
            <ul className="mt-1 space-y-0.5">
              {COMPTES_DEMO.map((c) => (
                <li key={c.identifiant}>
                  <button
                    type="button"
                    className="font-mono text-primary hover:underline"
                    onClick={() => {
                      setIdentifiant(c.identifiant);
                      setMotDePasse(MOT_DE_PASSE_DEMO);
                      setErreur("");
                    }}
                  >
                    {c.identifiant}
                  </button>{" "}
                  · {c.libelle}
                </li>
              ))}
            </ul>
          </details>
        </div>
        </div>
      </main>

      <footer className="border-t border-base-300 px-6 py-4 text-center text-xs text-base-content/50">
        © 2026 Institut International d&apos;Ingénierie de l&apos;Eau et de l&apos;Environnement (2iE) · Direction des Services Généraux
      </footer>
    </div>
  );
}
