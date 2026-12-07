"use client";

import AppShell from "@/Component/AppShell";
import { useResiGest } from "@/lib/store";

export default function ComptableLayout({ children }: LayoutProps<"/Comptable">) {
  const { etat } = useResiGest();
  const quitus = etat.etudiants.filter((e) => e.quitus === "soumis").length;
  const aEnregistrer = etat.paiements.filter((p) => p.statut === "en_attente").length;
  return (
    <AppShell
      role="comptable"
      espace="2iE · Comptabilité"
      items={[
        { href: "/Comptable", label: "Quitus", icon: "check", badge: quitus },
        { href: "/Comptable/paiements", label: "Loyers et cautions", icon: "wallet", badge: aEnregistrer },
        { href: "/Comptable/attestations", label: "Attestations", icon: "award" },
      ]}
    >
      {children}
    </AppShell>
  );
}
