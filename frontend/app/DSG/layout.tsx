"use client";

import AppShell from "@/Component/AppShell";
import { useResiGest } from "@/lib/store";

export default function DSGLayout({ children }: LayoutProps<"/DSG">) {
  const { etat } = useResiGest();
  const aInstruire = etat.demandes.filter((d) => d.statut === "soumise" || d.statut === "en_instruction").length;
  const aAttribuer = etat.demandes.filter((d) => d.statut === "validee").length;
  return (
    <AppShell
      role="dsg"
      espace="Espace gestionnaire DSG"
      items={[
        { href: "/DSG", label: "Tableau de bord", icon: "dashboard" },
        { href: "/DSG/demandes", label: "Demandes", icon: "inbox", badge: aInstruire },
        { href: "/DSG/attribution", label: "Attribution", icon: "key", badge: aAttribuer },
        { href: "/DSG/chambres", label: "Chambres", icon: "bed" },
      ]}
    >
      {children}
    </AppShell>
  );
}
