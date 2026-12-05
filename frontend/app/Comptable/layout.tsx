"use client";

import AppShell from "@/Component/AppShell";
import { useResiGest } from "@/lib/store";

export default function ComptableLayout({ children }: LayoutProps<"/Comptable">) {
  const { etat } = useResiGest();
  const quitus = etat.etudiants.filter((e) => e.quitus === "soumis").length;
  return (
    <AppShell role="comptable" espace="Espace comptabilité" items={[{ href: "/Comptable", label: "Quitus & paiements", icon: "wallet", badge: quitus }]}>
      {children}
    </AppShell>
  );
}
