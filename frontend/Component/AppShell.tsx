"use client";

import { usePathname, useRouter } from "next/navigation";
import React, { useEffect } from "react";
import { ACCUEIL_ROLE, LIBELLES_ROLE, Role } from "@/lib/data";
import { useResiGest } from "@/lib/store";
import Navbar from "./Navbar";
import Sidebar, { ItemNavigation, itemActif } from "./Sidebar";

/** Session de l'espace ouvert : sans session, retour à la connexion ; autre profil, retour à son espace. */
export function useSessionEspace(role: Role) {
  const { session, pret } = useResiGest();
  const router = useRouter();
  const autorise = session?.role === role;
  useEffect(() => {
    if (pret && !autorise) router.replace(session ? ACCUEIL_ROLE[session.role] : "/Connexion");
  }, [pret, autorise, session, router]);
  return pret && autorise ? session : null;
}

export function Chargement({ children }: { children?: React.ReactNode }) {
  return (
    <>
      <div className="grid min-h-screen place-items-center">
        <span className="loading loading-spinner loading-lg text-primary" />
      </div>
      {/* La page reste dans l'arbre (masquée) pendant le chargement de la session : Next.js
          peut ainsi la pré-rendre et valider la navigation instantanée (cacheComponents). */}
      {children && <div hidden>{children}</div>}
    </>
  );
}

/** Gabarit des espaces DSG, concierge et comptable : menu latéral et barre supérieure. */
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
  const { deconnecter } = useResiGest();
  const session = useSessionEspace(role);
  const router = useRouter();
  const pathname = usePathname();

  if (!session) return <Chargement>{children}</Chargement>;

  const drawerId = `drawer-${role}`;
  return (
    <div className="drawer lg:drawer-open">
      <input id={drawerId} type="checkbox" className="drawer-toggle" />
      <div className="drawer-content flex min-h-screen flex-col">
        <Navbar
          titre={itemActif(items, pathname)?.label ?? espace}
          nom={session.nom}
          role={LIBELLES_ROLE[role]}
          drawerId={drawerId}
          onDeconnexion={() => {
            deconnecter();
            router.replace("/Connexion");
          }}
        />
        {/* Clé sur l'utilisateur : un changement de compte remonte les pages, sans reprendre
            les saisies en cours du compte précédent (état conservé par cacheComponents). */}
        <main key={session.identifiant} className="w-full flex-1 px-4 py-6 lg:px-8">
          {children}
        </main>
      </div>
      <div className="drawer-side z-30">
        <label htmlFor={drawerId} className="drawer-overlay" aria-label="Fermer le menu" />
        <Sidebar items={items} espace={espace} />
      </div>
    </div>
  );
}

/** Introduction d'un écran : le titre est dans la barre supérieure, on garde ici la description et les actions. */
export function EnTetePage({ titre, description, actions }: { titre: string; description?: React.ReactNode; actions?: React.ReactNode }) {
  if (!description && !actions) return <h1 className="sr-only">{titre}</h1>;
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 className="sr-only">{titre}</h1>
        {description && <div className="text-sm text-base-content/60">{description}</div>}
      </div>
      {actions}
    </div>
  );
}
