import React from "react";

const CARRES = ["bg-2ie-rouge", "bg-2ie-jaune", "bg-2ie-vert", "bg-2ie-bleu"];

/** Logotype 2iE : « 2iE » en gris et les 4 carrés rouge, jaune, vert, bleu. */
export default function Logo2iE({
  taille = "md",
  inverse = false,
  avecNom = false,
}: {
  taille?: "sm" | "md" | "lg";
  /** Version claire, sur fond vert ou sombre. */
  inverse?: boolean;
  /** Affiche le nom complet de l'institut à droite. */
  avecNom?: boolean;
}) {
  const t = {
    sm: { texte: "text-2xl", carre: "size-1.5", gap: "gap-1", nom: "text-[0.6rem]" },
    md: { texte: "text-4xl", carre: "size-2", gap: "gap-1.5", nom: "text-xs" },
    lg: { texte: "text-6xl", carre: "size-3", gap: "gap-2", nom: "text-base" },
  }[taille];
  const couleur = inverse ? "text-white" : "text-2ie-gris";
  return (
    <span className="inline-flex items-center gap-3">
      <span className="inline-flex flex-col items-center leading-none">
        <span className={`${t.texte} font-bold tracking-tight ${couleur}`}>2iE</span>
        <span className={`mt-1 flex ${t.gap}`}>
          {CARRES.map((c) => (
            <span key={c} className={`${t.carre} ${c}`} />
          ))}
        </span>
      </span>
      {avecNom && (
        <span className={`${t.nom} font-light leading-tight ${inverse ? "text-white/90" : "text-2ie-gris"}`}>
          Institut International d&apos;Ingénierie
          <br />
          de l&apos;Eau et de l&apos;Environnement
        </span>
      )}
    </span>
  );
}

/** Liseré aux 4 couleurs du logo, signature visuelle 2iE. */
export function Lisere2iE({ className = "h-1" }: { className?: string }) {
  return (
    <div className={`flex w-full ${className}`} aria-hidden="true">
      {CARRES.map((c) => (
        <span key={c} className={`flex-1 ${c}`} />
      ))}
    </div>
  );
}

/** Pastille carrée du logo 2iE, comme dans les en-têtes des maquettes. */
export function Pastille2iE({ className = "size-9" }: { className?: string }) {
  return (
    <span className={`inline-grid shrink-0 place-items-center rounded-lg border border-base-300 bg-white ${className}`} aria-label="2iE">
      <span className="flex flex-col items-center leading-none">
        <span className="text-[0.7rem] font-bold tracking-tight text-2ie-gris">2iE</span>
        <span className="mt-0.5 flex gap-[2px]">
          {CARRES.map((c) => (
            <span key={c} className={`size-[3px] ${c}`} />
          ))}
        </span>
      </span>
    </span>
  );
}
