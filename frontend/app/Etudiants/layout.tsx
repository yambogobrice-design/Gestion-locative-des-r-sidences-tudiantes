"use client";

import AppShell from "@/Component/AppShell";

export default function EtudiantsLayout({ children }: LayoutProps<"/Etudiants">) {
  return (
    <AppShell
      role="etudiant"
      espace="Espace étudiant"
      items={[
        { href: "/Etudiants", label: "Mon espace", icon: "dashboard" },
        { href: "/Etudiants/verification", label: "Quitus semestriel", icon: "file" },
        { href: "/Etudiants/demande", label: "Demande de chambre", icon: "bed" },
      ]}
    >
      {children}
    </AppShell>
  );
}
