import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Les dossiers de routes ont des majuscules (/Connexion, /DSG…) et Next.js distingue la casse.
// On redirige donc /connexion, /dsg/demandes, /etudiants… vers la bonne écriture.
const ESPACES: Record<string, string> = {
  connexion: "Connexion",
  dsg: "DSG",
  etudiants: "Etudiants",
  etudiant: "Etudiants",
  concierge: "Concierge",
  comptable: "Comptable",
};

export function proxy(request: NextRequest) {
  const [, premier, ...reste] = request.nextUrl.pathname.split("/");
  const correct = ESPACES[premier?.toLowerCase() ?? ""];
  if (!correct) return;
  const chemin = ["", correct, ...reste.map((s) => s.toLowerCase())].join("/");
  if (chemin === request.nextUrl.pathname) return;
  const url = request.nextUrl.clone();
  url.pathname = chemin;
  return NextResponse.redirect(url);
}

export const config = {
  // Ne pas intercepter les fichiers internes de Next, les fichiers statiques (image.png…)
  // ni les appels à l'API relayés vers le backend (photos du passeport de chambre).
  matcher: ["/((?!_next/|api/|favicon.ico|.*\\.[a-zA-Z0-9]+$).*)"],
};
