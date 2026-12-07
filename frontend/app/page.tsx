import { redirect } from "next/navigation";

// Page de simple redirection : rien à afficher instantanément, on la retire de la validation
// de navigation instantanée (sinon Next.js signale la redirection comme une erreur en dev).
export const instant = false;

export default function Home() {
  redirect("/Connexion");
}
