"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import React, { useState } from "react";
import Icon from "@/Component/Icon";
import { ACCUEIL_ROLE, COMPTES_DEMO, Role } from "@/lib/data";
import { useResiGest } from "@/lib/store";

// TEMPORAIRE (pas de backend) : aucun contrôle des identifiants.
// Le bouton « Se connecter » ouvre l'espace du profil choisi ci-dessous.
export default function ConnexionPage() {
  const router = useRouter();
  const { connecter } = useResiGest();
  const [email, setEmail] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [voirMdp, setVoirMdp] = useState(false);
  const [role, setRole] = useState<Role>("dsg");
  const [envoi, setEnvoi] = useState(false);

  function soumettre(e: React.FormEvent) {
    e.preventDefault();
    const compte = COMPTES_DEMO.find((c) => c.role === role)!;
    setEnvoi(true);
    connecter({ role: compte.role, nom: compte.nom, email: email.trim() || compte.email, etudiantId: compte.etudiantId });
    router.push(ACCUEIL_ROLE[compte.role]);
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.15fr_1fr]">
      {/* Visuel : résidence de 2iE */}
      <div className="relative hidden lg:block">
        <Image src="/image.png" alt="Résidence étudiante de 2iE à Ouagadougou" fill priority sizes="55vw" className="object-cover" />
        <div className="absolute inset-0 bg-linear-to-t from-neutral/90 via-neutral/30 to-neutral/10" />
        <div className="absolute inset-x-0 bottom-0 p-12 text-neutral-content">
          <p className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs backdrop-blur">
            <Icon name="building" className="size-4" /> Direction des Services Généraux · 2iE
          </p>
          <h2 className="max-w-lg text-4xl font-semibold leading-tight">Résidences étudiantes du campus de 2iE</h2>
          <p className="mt-4 max-w-md text-neutral-content/80">
            Instruction des demandes, attribution des chambres, états des lieux et suivi des loyers, réunis dans un même outil.
          </p>
          <dl className="mt-8 flex gap-10 text-sm">
            <div>
              <dt className="text-neutral-content/60">Bâtiments garçons</dt>
              <dd className="text-lg font-semibold">B2 à B5</dd>
            </div>
            <div>
              <dt className="text-neutral-content/60">Bâtiments filles</dt>
              <dd className="text-lg font-semibold">B10 et B11</dd>
            </div>
          </dl>
        </div>
      </div>

      {/* Formulaire */}
      <div className="flex flex-col bg-base-100">
        {/* Bandeau image sur mobile */}
        <div className="relative h-48 lg:hidden">
          <Image src="/image.png" alt="Résidence étudiante de 2iE" fill priority sizes="100vw" className="object-cover" />
          <div className="absolute inset-0 bg-linear-to-t from-base-100 to-transparent" />
        </div>

        <div className="flex flex-1 items-center justify-center px-6 py-10 sm:px-12">
          <div className="w-full max-w-sm">
            <div className="mb-8 flex items-center gap-3">
              <span className="grid size-11 place-items-center rounded-xl bg-primary text-primary-content">
                <Icon name="building" className="size-6" />
              </span>
              <div>
                <p className="text-xl font-semibold">ResiGest</p>
                <p className="text-sm text-base-content/60">Gestion locative des résidences</p>
              </div>
            </div>

            <h1 className="text-2xl font-semibold tracking-tight">Connexion</h1>
            <p className="mt-1 text-sm text-base-content/60">Accédez à votre espace avec vos identifiants 2iE.</p>

            <form onSubmit={soumettre} className="mt-8 space-y-4" noValidate>
              <label className="block">
                <span className="mb-1 block text-sm font-medium">Adresse e-mail</span>
                <span className="input w-full">
                  <Icon name="mail" className="size-4 opacity-50" />
                  <input
                    type="email"
                    autoComplete="username"
                    placeholder="prenom.nom@2ie.edu"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </span>
              </label>
              <label className="block">
                <span className="mb-1 block text-sm font-medium">Mot de passe</span>
                <span className="input w-full">
                  <Icon name="lock" className="size-4 opacity-50" />
                  <input
                    type={voirMdp ? "text" : "password"}
                    autoComplete="current-password"
                    placeholder="••••••••"
                    value={motDePasse}
                    onChange={(e) => setMotDePasse(e.target.value)}
                  />
                  <button type="button" className="text-xs text-base-content/60 hover:text-base-content" onClick={() => setVoirMdp((v) => !v)}>
                    {voirMdp ? "Masquer" : "Afficher"}
                  </button>
                </span>
              </label>

              <div>
                <span className="mb-1 block text-sm font-medium">Profil</span>
                <div className="grid grid-cols-2 gap-2">
                  {COMPTES_DEMO.map((c) => (
                    <button
                      key={c.role}
                      type="button"
                      className={`btn btn-sm ${role === c.role ? "btn-secondary" : "btn-outline"}`}
                      onClick={() => setRole(c.role)}
                    >
                      {c.libelle}
                    </button>
                  ))}
                </div>
              </div>

              <button type="submit" className="btn btn-primary w-full" disabled={envoi}>
                {envoi ? <span className="loading loading-spinner loading-sm" /> : "Se connecter"}
              </button>
              <p className="text-center text-xs text-base-content/50">
                Mode démonstration : l&apos;e-mail et le mot de passe ne sont pas vérifiés.
              </p>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
