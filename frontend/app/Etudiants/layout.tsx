"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Chargement, useSessionEspace } from "@/Component/AppShell";
import Cloche from "@/Component/Cloche";
import Icon, { NomIcone } from "@/Component/Icon";
import { Pastille2iE } from "@/Component/Logo2iE";
import { useEtudiant, useResiGest } from "@/lib/store";

const ONGLETS: { href: string; label: string; icon: NomIcone; actifSur?: string[] }[] = [
  { href: "/Etudiants", label: "Ma demande", icon: "file", actifSur: ["/Etudiants/demande"] },
  { href: "/Etudiants/verification", label: "Quitus", icon: "check" },
  { href: "/Etudiants/solde", label: "Mon solde", icon: "wallet" },
  { href: "/Etudiants/profil", label: "Profil", icon: "user" },
];

/** Espace étudiant : présentation mobile des maquettes 2 à 4 (en-tête, contenu, onglets en bas). */
export default function EtudiantsLayout({ children }: LayoutProps<"/Etudiants">) {
  const session = useSessionEspace("etudiant");
  const { deconnecter, chargement } = useResiGest();
  const etu = useEtudiant(session?.etudiantId);
  const pathname = usePathname();
  const router = useRouter();

  // Le spinner ne reste affiché que pendant le chargement : en cas d'erreur,
  // l'écran se rend quand même et le message d'erreur reste visible.
  if (!session || (!etu && chargement)) return <Chargement>{children}</Chargement>;

  return (
    <div className="flex min-h-screen w-full flex-col bg-base-200">
        <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-base-300 bg-base-100 px-4 py-3 lg:px-8 print:hidden">
          <Pastille2iE />
          <div className="min-w-0 flex-1 leading-tight">
            <p className="font-semibold text-primary">ResiGest</p>
            <p className="truncate text-xs text-base-content/60">
              {session.nom} {etu ? <span>· <span className="font-mono">{etu.matricule}</span></span> : null}
            </p>
          </div>
          <span className="badge badge-sm badge-soft badge-primary">Étudiant</span>
          <Cloche />
          <button
            className="btn btn-ghost btn-sm btn-square"
            title="Se déconnecter"
            aria-label="Se déconnecter"
            onClick={() => {
              deconnecter();
              router.replace("/Connexion");
            }}
          >
            <Icon name="logout" className="size-4" />
          </button>
        </header>

        <main key={session.identifiant} className="w-full flex-1 px-4 py-5 lg:px-8">
          {children}
        </main>

        <nav className="sticky bottom-0 z-20 grid grid-cols-4 border-t border-base-300 bg-base-100 px-2 py-2 print:hidden" aria-label="Navigation étudiant">
          {ONGLETS.map((o) => {
            const actif = pathname === o.href || o.actifSur?.some((p) => pathname.startsWith(p));
            return (
              <Link
                key={o.href}
                href={o.href}
                aria-current={actif ? "page" : undefined}
                className={`flex flex-col items-center gap-1 rounded-field py-1.5 text-[11px] ${
                  actif ? "bg-primary/10 font-semibold text-primary" : "text-base-content/60 hover:text-base-content"
                }`}
              >
                <Icon name={o.icon} className="size-5" />
                {o.label}
              </Link>
            );
          })}
        </nav>
    </div>
  );
}
