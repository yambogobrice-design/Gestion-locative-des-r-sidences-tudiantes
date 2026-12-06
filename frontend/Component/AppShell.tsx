"use client";

import { useRouter } from "next/navigation";
import React, { useEffect } from "react";
import { COMPTES_DEMO, Role } from "@/lib/data";
import { useResiGest } from "@/lib/store";
import Footer from "./Footer";
import Navbar from "./Navbar";
import Sidebar, { ItemNavigation } from "./Sidebar";

const LIBELLES_ROLE: Record<Role, string> = {
  dsg: "Gestionnaire DSG",
  etudiant: "Étudiant",
  concierge: "Concierge",
  comptable: "Comptable",
};

/** Gabarit commun des espaces connectés : contrôle du rôle, menu latéral, barre supérieure. */
export default function AppShell({
  role,
  espace,
  items,
  children,
}: {
  role: Role;
  espace: string;
  items: ItemNavigation[];
  children: React.ReactNode;
}) {
  const { session, pret, connecter, deconnecter } = useResiGest();
  const router = useRouter();
  const autorise = session?.role === role;

  // TEMPORAIRE (pas de backend) : pas de contrôle d'accès.
  // En ouvrant directement l'URL d'un espace, on prend le profil de démonstration de cet espace.
  // À remplacer par une vraie vérification de session quand l'API sera prête.
  useEffect(() => {
    if (pret && !autorise) {
      const demo = COMPTES_DEMO.find((c) => c.role === role)!;
      connecter({ role, nom: demo.nom, email: demo.email, etudiantId: demo.etudiantId });
    }
  }, [pret, autorise, role, connecter]);

  if (!pret || !autorise) {
    return (
      <div className="grid min-h-screen place-items-center">
        <span className="loading loading-spinner loading-lg text-primary" />
      </div>
    );
  }

  const drawerId = `drawer-${role}`;
  return (
    <div className="drawer lg:drawer-open">
      <input id={drawerId} type="checkbox" className="drawer-toggle" />
      <div className="drawer-content flex min-h-screen flex-col">
        <Navbar
          nom={session.nom}
          role={LIBELLES_ROLE[role]}
          drawerId={drawerId}
          onDeconnexion={() => {
            deconnecter();
            router.replace("/Connexion");
          }}
        />
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 lg:px-8">{children}</main>
        <Footer />
      </div>
      <div className="drawer-side z-30">
        <label htmlFor={drawerId} className="drawer-overlay" aria-label="Fermer le menu" />
        <Sidebar items={items} espace={espace} />
      </div>
    </div>
  );
}

export function EnTetePage({ titre, description, actions }: { titre: string; description?: string; actions?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{titre}</h1>
        {description && <p className="mt-1 text-sm text-base-content/60">{description}</p>}
      </div>
      {actions}
    </div>
  );
}
