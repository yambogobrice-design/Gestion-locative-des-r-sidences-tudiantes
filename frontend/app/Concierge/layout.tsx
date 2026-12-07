"use client";

import AppShell from "@/Component/AppShell";
import { useResiGest } from "@/lib/store";

export default function ConciergeLayout({ children }: LayoutProps<"/Concierge">) {
  const { etat } = useResiGest();
  const cles = etat.demandes.filter((d) => d.statut === "attribuee" && !d.clesRemises).length;
  return (
    <AppShell role="concierge" espace="Espace concierge" items={[{ href: "/Concierge", label: "Clés & états des lieux", icon: "clipboard", badge: cles }]}>
      {children}
    </AppShell>
  );
}
