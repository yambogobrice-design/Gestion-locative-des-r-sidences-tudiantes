"use client";

import { usePathname, useRouter } from "next/navigation";
import React, { useEffect } from "react";
import { COMPTES_DEMO, LIBELLES_ROLE, Role } from "@/lib/data";
import { useResiGest } from "@/lib/store";
import Navbar from "./Navbar";
import Sidebar, { ItemNavigation, itemActif } from "./Sidebar";

/** Connexion automatique au profil de démonstration de l'espace ouvert directement par URL. */
export function useSessionEspace(role: Role) {
  const { session, pret, connecter } = useResiGest();
  const autorise = session?.role === role;
  // TEMPORAIRE (pas de backend) : pas de contrôle d'accès.
  // À remplacer par une vraie vérification de session quand l'API sera prête.
  useEffect(() => {
    if (pret && !autorise) {
      const demo = COMPTES_DEMO.find((c) => c.role === role)!;
      connecter({ role, nom: demo.nom, email: demo.email, etudiantId: demo.etudiantId });
    }
  }, [pret, autorise, role, connecter]);
  return pret && autorise ? session : null;
}

export function Chargement() {
  return (
    <div className="grid min-h-screen place-items-center">
      <span className="loading loading-spinner loading-lg text-primary" />
    </div>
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

  if (!session) return <Chargement />;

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
        <main className="w-full flex-1 px-4 py-6 lg:px-8">{children}</main>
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
