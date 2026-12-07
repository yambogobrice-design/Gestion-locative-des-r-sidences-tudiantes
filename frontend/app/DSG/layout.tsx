"use client";

import AppShell from "@/Component/AppShell";
import { useResiGest } from "@/lib/store";

export default function DSGLayout({ children }: LayoutProps<"/DSG">) {
  const { etat } = useResiGest();
  const aInstruire = etat.demandes.filter((d) => d.statut === "soumise" || d.statut === "en_instruction").length;
  const aAttribuer = etat.demandes.filter((d) => d.statut === "validee").length;
  const propositions = etat.passeports.filter((p) => p.statut === "PROPOSITION").length;
  return (
    <AppShell
      role="dsg"
      espace="2iE · DSG"
      items={[
        { href: "/DSG", label: "Tableau de bord", icon: "dashboard" },
        { href: "/DSG/chambres", label: "Chambres", icon: "bed" },
        { href: "/DSG/demandes", label: "Demandes", icon: "inbox", badge: aInstruire },
        { href: "/DSG/attribution", label: "Attributions", icon: "key", badge: aAttribuer },
        { href: "/DSG/propositions", label: "Propositions", icon: "scale", badge: propositions },
      ]}
    >
      {children}
    </AppShell>
  );
}
