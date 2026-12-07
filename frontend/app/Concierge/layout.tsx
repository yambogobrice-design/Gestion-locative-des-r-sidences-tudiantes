"use client";

import AppShell from "@/Component/AppShell";
import { useResiGest } from "@/lib/store";

export default function ConciergeLayout({ children }: LayoutProps<"/Concierge">) {
  const { etat } = useResiGest();
  const cles = etat.demandes.filter((d) => d.statut === "attribuee" && !d.clesRemises).length;
  const enCours = etat.passeports.filter((p) => p.statut === "ANALYSE").length;
  return (
    <AppShell
      role="concierge"
      espace="2iE · Conciergerie"
      items={[
        { href: "/Concierge", label: "Remise des clés", icon: "key", badge: cles },
        { href: "/Concierge/passeport", label: "Passeport de sortie", icon: "qr", badge: enCours },
      ]}
    >
      {children}
    </AppShell>
  );
}
